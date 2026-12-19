from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.middleware.csrf import rotate_token
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_http_methods, require_POST

from apps.core.models import Tenant

from .models import ManagedSpace
from .spaces import SESSION_KEY, available_spaces, can_manage_spaces, create_space


class SpaceForm(forms.Form):
    name = forms.CharField(label=_("Nom du dossier"), max_length=200)
    code = forms.SlugField(label=_("Code du dossier"), max_length=50)
    kind = forms.ChoiceField(label=_("Type de dossier"), choices=ManagedSpace.Kind.choices)
    contact = forms.CharField(label=_("Contact principal"), max_length=160, required=False)
    email = forms.EmailField(label=_("E-mail"), required=False)
    phone = forms.CharField(label=_("Téléphone"), max_length=30, required=False)
    is_active = forms.BooleanField(label=_("Dossier actif"), required=False, initial=True)

    def __init__(self, *args, space=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.space = space
        if space:
            for field in ("code", "kind"):
                self.fields[field].disabled = True

    def clean_code(self):
        code = self.cleaned_data["code"].lower()
        if self.space is None and Tenant.objects.filter(code=code).exists():
            raise forms.ValidationError(_("Ce code de dossier est déjà utilisé."))
        return code


@login_required
@require_http_methods(["GET", "POST"])
def space_admin(request, pk=None):
    owner = request.account_user
    if not can_manage_spaces(owner):
        raise PermissionDenied
    space = get_object_or_404(available_spaces(owner), pk=pk) if pk is not None else None
    initial = None
    if space:
        initial = {"name": space.tenant.name, "code": space.tenant.code, "kind": space.kind,
                   "contact": space.contact, "email": space.email, "phone": space.phone,
                   "is_active": space.tenant.is_active}
    form = SpaceForm(request.POST if request.method == "POST" else None, initial=initial, space=space)
    if request.method == "POST" and form.is_valid():
        values = form.cleaned_data
        if space:
            with transaction.atomic():
                space.tenant.name = values["name"]
                space.tenant.is_active = values["is_active"]
                space.tenant.save(update_fields=["name", "is_active"])
                for field in ("contact", "email", "phone"):
                    setattr(space, field, values[field])
                space.save(update_fields=["contact", "email", "phone"])
        else:
            try:
                space = create_space(owner, **values)
            except IntegrityError:
                if not Tenant.objects.filter(code=values["code"]).exists():
                    raise
                form.add_error("code", _("Ce code de dossier est déjà utilisé."))
                space = None
        if space:
            if not space.tenant.is_active and request.session.get(SESSION_KEY) == space.pk:
                request.session.pop(SESSION_KEY, None)
                rotate_token(request)
            messages.success(request, _("Dossier enregistré."))
            return redirect("accounts:space_admin")
    return render(request, "accounts/spaces.html", {
        "spaces": available_spaces(owner), "home": owner.tenant, "form": form, "editing": space,
    })


@login_required
@require_POST
def switch_space(request):
    owner = request.account_user
    if not can_manage_spaces(owner):
        raise PermissionDenied
    pk = request.POST.get("space", "")
    if pk:
        if not pk.isascii() or not pk.isdecimal() or len(pk) > 18:
            raise PermissionDenied
        space = get_object_or_404(available_spaces(owner).filter(
            tenant__is_active=True, operator__is_active=True,
        ), pk=pk)
        request.session[SESSION_KEY] = space.pk
    else:
        request.session.pop(SESSION_KEY, None)
    rotate_token(request)
    return redirect("accounts:user_list" if request.POST.get("manage_users") == "1" else "dashboard:home")
