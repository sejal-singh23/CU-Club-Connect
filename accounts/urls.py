from django.urls import path

from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('login/', views.login_view),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),
    path('profile/edit/', views.edit_profile_view, name='edit_profile'),
    path('profile/remove-photo/', views.remove_profile_photo_view, name='remove_profile_photo'),
    path('club-admin/login/', views.club_admin_login_view, name='club_admin_login'),
    path('club-admin/register/', views.club_admin_register_view, name='club_admin_register'),
    path('superuser/login/', views.superuser_login_view, name='superuser_login'),
    path('superuser/register/', views.superuser_register_view, name='superuser_register'),
]
