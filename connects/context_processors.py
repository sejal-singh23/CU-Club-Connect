from .models import ClubAdminProfile, Notification


def unread_notifications_count(request):
    if not request.user.is_authenticated:
        return {'unread_notifications_count': 0}

    try:
        _ = request.user.club_admin_profile
        return {'unread_notifications_count': 0}
    except ClubAdminProfile.DoesNotExist:
        count = Notification.objects.filter(recipient=request.user, is_read=False).count()
        return {'unread_notifications_count': count}
