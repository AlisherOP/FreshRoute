from .roles import account_url, mark_active, nav_links, role_of


def navigation(request):
    user = getattr(request, "user", None)
    if user is None:
        return {}
    return {
        "nav_links": mark_active(nav_links(user), request.path),
        "account_url": account_url(user) if user.is_authenticated else None,
        "user_role": role_of(user),
    }
