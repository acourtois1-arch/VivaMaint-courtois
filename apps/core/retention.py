"""Purge des dossiers clients et du matériel réformé arrivée à échéance."""
import logging
from itertools import chain
from pathlib import PurePosixPath

from django.apps import apps
from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.core.files.storage import default_storage
from django.db import DEFAULT_DB_ALIAS, models, transaction
from django.db.models.deletion import Collector, ProtectedError
from django.utils import timezone

from apps.accounts.models import ManagedSpace
from apps.assets.models import Equipment
from apps.core.models import Attachment, AuditLog, PurgedFile, Tenant

logger = logging.getLogger("easymaint")

EQUIPMENT_DEPENDENCIES = {
    "assets.equipmentcontrol", "assets.equipmentmaintenance",
    "preventive.preventiveplan", "workorders.workorder", "workorders.workrequest",
}


class RetentionCollector(Collector):
    """Étend la collecte Django uniquement pour les dépendances à purger explicitement."""

    def __init__(self, tenant_id, equipment_id=None):
        super().__init__(using=DEFAULT_DB_ALIAS, origin=self)
        self.tenant_id = tenant_id
        self.equipment_id = equipment_id

    def can_fast_delete(self, objs, from_field=None):
        # Vérifier la portée et recenser les fichiers, y compris sur les feuilles.
        return False

    def related_objects(self, related_model, related_fields, objs):
        rows = super().related_objects(related_model, related_fields, objs)
        if hasattr(related_model, "tenant_id") and rows.exclude(tenant_id=self.tenant_id).exists():
            raise ValueError(f"Référence hors dossier ({related_model._meta.label})")
        return rows

    def collect(self, objs, *args, **kwargs):
        try:
            super().collect(objs, *args, **kwargs)
        except ProtectedError as error:
            source = objs[0].__class__
            groups = {}
            for obj in error.protected_objects:
                model = obj.__class__
                if self.equipment_id is not None and (
                    model._meta.label_lower not in EQUIPMENT_DEPENDENCIES
                    or obj.equipment_id != self.equipment_id
                ):
                    raise
                if getattr(obj, "tenant_id", None) != self.tenant_id:
                    raise
                groups.setdefault(model, []).append(obj)
            for batch in groups.values():
                self.collect(batch, source=source, fail_on_restricted=False)


def file_fields(model):
    return [field for field in model._meta.concrete_fields if isinstance(field, models.FileField)]


def collect_equipment_extras(collector):
    # Les pièces jointes génériques et le journal n'ont pas de FK vers la fiche métier.
    for model, objects in list(collector.data.items()):
        content_type = ContentType.objects.get_for_model(model)
        for batch in collector.get_del_batches(list(objects), [model._meta.pk]):
            ids = [obj.pk for obj in batch]
            collector.collect(Attachment.all_tenants.filter(
                tenant_id=collector.tenant_id, content_type=content_type, object_id__in=ids,
            ))
            AuditLog.objects.filter(tenant_id=collector.tenant_id, object_type=model._meta.label,
                                    object_id__in=map(str, ids)).delete()


def queue_files(collector):
    names = set()
    for model, objects in collector.data.items():
        fields = file_fields(model)
        if not fields:
            continue
        for batch in collector.get_del_batches(list(objects), [model._meta.pk]):
            rows = model._base_manager.filter(pk__in=[obj.pk for obj in batch])
            names.update(name for name in chain.from_iterable(rows.values_list(*(f.name for f in fields))) if name)
    PurgedFile.objects.bulk_create([PurgedFile(name=name) for name in names], ignore_conflicts=True)


@transaction.atomic
def purge_client(pk, now):
    space = ManagedSpace.objects.select_for_update().filter(
        pk=pk, kind=ManagedSpace.Kind.CLIENT, purge_at__lte=now,
    ).first()
    if space is None:
        return
    tenant = Tenant.objects.select_for_update().get(pk=space.tenant_id)
    if tenant.is_active:
        raise ValueError("Le dossier à purger est encore actif.")
    collector = RetentionCollector(tenant.pk)
    collector.collect([tenant])
    queue_files(collector)
    PurgedFile.objects.get_or_create(name=f"tenant_{tenant.pk}", defaults={"is_directory": True})
    collector.delete()


@transaction.atomic
def purge_equipment(pk, now):
    equipment = Equipment.all_tenants.select_for_update().filter(
        pk=pk, status=Equipment.Status.RETIRED, purge_at__lte=now, tenant__is_active=True,
    ).first()
    if equipment is None:
        return
    collector = RetentionCollector(equipment.tenant_id, equipment.pk)
    collector.collect([equipment])
    collect_equipment_extras(collector)
    queue_files(collector)
    collector.delete()


def delete_file(name, model_fields):
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError("Chemin de fichier invalide")
    # Des rapports peuvent avoir une référence dans plusieurs tables.
    if not any(model._base_manager.filter(**{field.name: name}).exists()
               for model, fields in model_fields for field in fields):
        default_storage.delete(name)


def queue_directory(directory):
    try:
        directories, files = default_storage.listdir(directory)
    except FileNotFoundError:
        return
    PurgedFile.objects.bulk_create(
        [PurgedFile(name=f"{directory}/{name}", is_directory=True) for name in directories]
        + [PurgedFile(name=f"{directory}/{name}") for name in files],
        ignore_conflicts=True,
    )


def delete_queued_files():
    model_fields = [(model, file_fields(model)) for model in apps.get_models()]
    # Parcourir d'abord les préfixes, puis vider la file des fichiers.
    while directories := list(PurgedFile.objects.filter(is_directory=True)):
        discovered = False
        for row in directories:
            try:
                queue_directory(row.name)
                row.delete()
                discovered = True
            except Exception:
                logger.exception("Impossible de parcourir un espace de stockage à purger (entrée %s)", row.pk)
        if not discovered:
            break
    for row in PurgedFile.objects.filter(is_directory=False).iterator():
        try:
            delete_file(row.name, model_fields)
            row.delete()
        except Exception:
            logger.exception("Impossible de supprimer un fichier en attente (entrée %s)", row.pk)


def run_retention(now=None):
    if settings.DEPLOYMENT_MODE != "onprem":
        return
    now = now or timezone.now()
    clients = ManagedSpace.objects.filter(kind=ManagedSpace.Kind.CLIENT, purge_at__lte=now)
    equipment = Equipment.all_tenants.filter(
        status=Equipment.Status.RETIRED, purge_at__lte=now, tenant__is_active=True,
    )
    for queryset, purge in ((clients, purge_client), (equipment, purge_equipment)):
        for pk in queryset.values_list("pk", flat=True).iterator():
            try:
                purge(pk, now)
            except Exception:
                logger.exception("Purge différée en échec (%s %s)", queryset.model._meta.label, pk)
    delete_queued_files()
