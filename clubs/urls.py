from django.urls import path

from . import views

urlpatterns = [
    path('clubs/', views.clubs_view, name='clubs'),
    path('clubs/<int:club_id>/join/', views.join_club_view, name='join_club'),
    path('club-admin/', views.club_admin_dashboard_view, name='club_admin_dashboard'),
    path(
        'club-admin/requests/<int:request_id>/<str:action>/',
        views.update_request_status_view,
        name='update_request_status',
    ),
]
