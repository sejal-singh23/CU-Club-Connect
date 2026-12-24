from django.urls import path

from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('login/', views.login_view),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('clubs/', views.clubs_view, name='clubs'),
    path('clubs/<int:club_id>/join/', views.join_club_view, name='join_club'),
    path('events/', views.events_view, name='events'),
]
