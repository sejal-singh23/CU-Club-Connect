from django.urls import path

from . import views

urlpatterns = [
    # Student auth & pages
    path('', views.login_view, name='login'),
    path('login/', views.login_view),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('clubs/', views.clubs_view, name='clubs'),
    path('clubs/<int:club_id>/join/', views.join_club_view, name='join_club'),
    path('events/', views.events_view, name='events'),
    path('events/<int:event_id>/register/', views.event_register_view, name='event_register'),
    path('announcements/', views.announcements_view, name='announcements'),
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
    path('profile/', views.profile_view, name='profile'),

    # Club admin auth & management pages
    path('club-admin/login/', views.club_admin_login_view, name='club_admin_login'),
    path('club-admin/register/', views.club_admin_register_view, name='club_admin_register'),
    path('club-admin/', views.club_admin_dashboard_view, name='club_admin_dashboard'),
    path(
        'club-admin/requests/<int:request_id>/<str:action>/',
        views.update_request_status_view,
        name='update_request_status',
    ),
    path('club-admin/events/', views.club_admin_events_view, name='club_admin_events'),
    path(
        'club-admin/events/<int:event_id>/registration/',
        views.club_admin_event_registration_view,
        name='club_admin_event_registration',
    ),
    path(
        'club-admin/announcements/',
        views.club_admin_announcements_view,
        name='club_admin_announcements',
    ),
    path(
        'club-admin/notifications/',
        views.club_admin_notifications_view,
        name='club_admin_notifications',
    ),
]
