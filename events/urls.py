from django.urls import path

from . import views

urlpatterns = [
    path('events/', views.events_view, name='events'),
    path('events/<int:event_id>/register/', views.event_register_view, name='event_register'),
    path('club-admin/events/', views.club_admin_events_view, name='club_admin_events'),
    path(
        'club-admin/events/<int:event_id>/registration/',
        views.club_admin_event_registration_view,
        name='club_admin_event_registration',
    ),
]
