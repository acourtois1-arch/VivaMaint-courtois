"""Gestion des dossiers en installation locale et sélection de leur identité."""
from uuid import uuid4

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils.translation import gettext as _

from apps.core.models import Tenant
from apps.core.tenancy import tenant_context

from .models import ManagedSpace, Role, User
from .services import ensure_default_roles

SESSION_KEY = "courtois_space"


def can_manage_spaces(user):
    return (
        settings.DEPLOYMENT_MODE == "onprem"
        and user is not None
        and user.is_authenticated
        and user.manages_spaces
        and user.tenant_id is not None
        and user.tenant.is_active
        and user.role_id is not None
        and user.role.code == "admin"
        and user.has_capability("settings.manage")
        and not ManagedSpace.objects.filter(tenant_id=user.tenant_id).exists()
    )


def available_spaces(owner):
    spaces = ManagedSpace.objects.filter(owner=owner) if can_manage_spaces(owner) else ManagedSpace.objects.none()
    return spaces.select_related("tenant", "operator").order_by("-kind", "tenant__name")


def accessible_spaces(owner):
    return available_spaces(owner).filter(tenant__is_active=True, operator__is_active=True, purge_at__isnull=True)


def operator_access_valid(user):
    space = ManagedSpace.objects.filter(operator=user).select_related("owner__role", "owner__tenant").first()
    return space is None or (
        space.tenant_id == user.tenant_id and space.purge_at is None and can_manage_spaces(space.owner)
    )


def workspace_login_owner(user):
    space = ManagedSpace.objects.filter(operator=user).select_related("owner__role", "owner__tenant").first()
    return space.owner if space else user


def workspace_actor(owner, code):
    if code == owner.tenant.code:
        return owner
    space = accessible_spaces(owner).filter(tenant__code=code).first()
    return space.operator if space else None


def workspace_data(user):
    owner = workspace_login_owner(user)
    data = {"current": {"code": user.tenant.code, "name": user.tenant.name}, "choices": []}
    if not can_manage_spaces(owner):
        return data
    data["choices"] = [{"code": owner.tenant.code, "name": owner.tenant.name, "kind": "professional"}]
    data["choices"].extend(
        {"code": space.tenant.code, "name": space.tenant.name, "kind": space.kind}
        for space in accessible_spaces(owner)
    )
    return data


@transaction.atomic
def create_space(owner, *, name, code, kind, contact="", email="", phone="", is_active=True):
    if not can_manage_spaces(owner):
        raise PermissionDenied
    home = owner.tenant
    tenant = Tenant.objects.create(
        name=name, code=code, currency_code=home.currency_code,
        currency_decimals=home.currency_decimals, time_zone=home.time_zone, is_active=is_active,
    )
    ensure_default_roles(tenant)
    with tenant_context(tenant):
        if kind == ManagedSpace.Kind.CLIENT:
            Role.objects.create(code="client_access", name=_("Accès client"), is_system=True, capabilities=[
                "assets.view", "maintenance.record", "workorders.view", "requests.create",
            ])
        admin_role = Role.objects.get(code="admin")
    operator = User(
        username=f"dossier-{uuid4().hex}", first_name=owner.first_name or owner.username[:150],
        last_name=owner.last_name, tenant=tenant, role=admin_role,
    )
    operator.set_unusable_password()
    operator.save()
    return ManagedSpace.objects.create(tenant=tenant, owner=owner, operator=operator,
                                       kind=kind, contact=contact, email=email, phone=phone)
