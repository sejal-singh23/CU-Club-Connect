from clubs.models import ClubAdminProfile
from notifications.models import Notification

from .models import UserProfile


def user_header_context(request):
    if not request.user.is_authenticated:
        return {
            'unread_notifications_count': 0,
            'nav_profile_photo_url': '',
        }

    photo_url = ''
    try:
        profile = request.user.profile
        if profile.photo:
            photo_url = profile.photo.url
    except UserProfile.DoesNotExist:
        photo_url = ''

    if request.user.is_superuser:
        return {
            'unread_notifications_count': 0,
            'nav_profile_photo_url': photo_url,
        }

    try:
        _ = request.user.club_admin_profile
        return {
            'unread_notifications_count': 0,
            'nav_profile_photo_url': photo_url,
        }
    except ClubAdminProfile.DoesNotExist:
        count = Notification.objects.filter(
            recipient=request.user, is_read=False
        ).count()
        return {
            'unread_notifications_count': count,
            'nav_profile_photo_url': photo_url,
        }
