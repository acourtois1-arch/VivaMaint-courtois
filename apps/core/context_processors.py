from apps.accounts.spaces import available_spaces, can_manage_spaces

from .navigation import NAVIGATION, SETTINGS_NAVIGATION, build_menu


def easymaint(request):
    """Variables communes à toutes les pages : entreprise, menu filtré par les droits."""
    from django.conf import settings

    branding = {"app_name": settings.EASYMAINT_NAME, "easymaint_version": settings.EASYMAINT_VERSION}
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return {**branding, "tenant": None}
    resolver = getattr(request, "resolver_match", None)
    active = getattr(request, "nav_active", None)
    if active is None and resolver is not None:
        active = resolver.url_name and _guess_active(resolver.namespace, resolver.url_name)
    owner = getattr(request, "account_user", user)
    manages_spaces = can_manage_spaces(owner)
    return {
        **branding,
        "manages_spaces": manages_spaces,
        "home_space": owner.tenant if manages_spaces else None,
        "managed_spaces": available_spaces(owner).filter(tenant__is_active=True, operator__is_active=True) if manages_spaces else (),

        "tenant": getattr(request, "tenant", None),
        "main_menu": build_menu(user, NAVIGATION, active),
        "settings_menu": build_menu(user, SETTINGS_NAVIGATION, active),
    }


def _guess_active(namespace, url_name):
    if namespace == "dashboard":
        return "home"
    if namespace == "core" and url_name == "backups":
        return "backups"
    if namespace == "assets":
        if url_name == "control_deadlines":
            return "control_deadlines"
        if url_name.startswith("location"):
            return "locations"
        if url_name.startswith(("family", "manufacturer")):
            return "referentials"
        return "equipment"
    if namespace == "workorders":
        if url_name in ("correction_list", "correction_apply"):
            return "corrections"
        if url_name in ("quick_maintenance", "quick_maintenance_create"):
            return "quick_maintenance"
        if url_name.startswith("request"):
            return "requests"
        if url_name.startswith("failure"):
            return "failure_codes"
        if url_name in ("my_work_orders", "wo_execute"):
            return "my_orders"
        return "work_orders"
    if namespace == "preventive":
        if url_name == "planning":
            return "planning"
        if url_name == "wo_postpone":
            return "work_orders"
        return "preventive"
    if namespace == "condition":
        return "condition"
    if namespace == "inventory":
        return "inventory"
    if namespace == "finance":
        return "finance"
    if namespace == "kpi":
        return "kpi"
    if namespace == "imports":
        return "imports"
    if namespace == "workforce":
        return "workforce"
    if namespace == "accounts":
        if url_name.startswith("role"):
            return "roles"
        if url_name.startswith("audit"):
            return "audit"
        if url_name.startswith("user"):
            return "users"
    return None
