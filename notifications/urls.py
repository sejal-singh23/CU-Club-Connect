from django.urls import path

from . import views

urlpatterns = [
    path('notifications/', views.notifications_view, name='notifications'),
    path(
        'notifications/<int:notification_id>/read/',
        views.mark_notification_read_view,
        name='mark_notification_read',
    ),
    path(
        'notifications/read-all/',
        views.mark_all_notifications_read_view,
        name='mark_all_notifications_read',
    ),
    path(
        'club-admin/notifications/',
        views.club_admin_notifications_view,
        name='club_admin_notifications',
    ),
]
