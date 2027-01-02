from django.urls import path

from . import views

urlpatterns = [
    path('announcements/', views.announcements_view, name='announcements'),
    path(
        'club-admin/announcements/',
        views.club_admin_announcements_view,
        name='club_admin_announcements',
    ),
]
