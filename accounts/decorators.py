from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect

from clubs.models import ClubAdminProfile


def get_admin_profile(user):
    if not user.is_authenticated:
        return None
    try:
        return user.club_admin_profile
    except ClubAdminProfile.DoesNotExist:
        return None


def redirect_for_user(user):
    if user.is_superuser:
        return redirect('superuser_dashboard')
    if get_admin_profile(user) is not None:
        return redirect('club_admin_dashboard')
    return redirect('clubs')


def club_admin_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('club_admin_login')
        if get_admin_profile(request.user) is None:
            messages.error(request, 'Access denied. Please login with a club admin account.')
            return redirect('clubs')
        return view_func(request, *args, **kwargs)

    return wrapper


def superuser_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('superuser_login')
        if not request.user.is_superuser:
            messages.error(request, 'Access denied. Please login with a super user account.')
            return redirect_for_user(request.user)
        return view_func(request, *args, **kwargs)

    return wrapper
