from django.urls import path

from . import views

urlpatterns = [
    path('superuser/', views.superuser_dashboard_view, name='superuser_dashboard'),
    path('superuser/clubs/', views.superuser_clubs_view, name='superuser_clubs'),
    path(
        'superuser/clubs/<int:club_id>/delete/',
        views.superuser_delete_club_view,
        name='superuser_delete_club',
    ),
    path('superuser/students/', views.superuser_students_view, name='superuser_students'),
    path(
        'superuser/students/<int:student_id>/delete/',
        views.superuser_delete_student_view,
        name='superuser_delete_student',
    ),
    path('superuser/assign/', views.superuser_assign_view, name='superuser_assign'),
    path(
        'superuser/assign/admin/<int:profile_id>/remove/',
        views.superuser_remove_admin_view,
        name='superuser_remove_admin',
    ),
    path(
        'superuser/announcements/',
        views.superuser_announcements_view,
        name='superuser_announcements',
    ),
    path(
        'superuser/announcements/<int:announcement_id>/delete/',
        views.superuser_delete_announcement_view,
        name='superuser_delete_announcement',
    ),
]
