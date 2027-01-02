from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Case, IntegerField, When
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import club_admin_required, get_admin_profile
from announcements.models import Announcement
from events.models import Event

from .models import Club, JoinRequest


@login_required
def clubs_view(request):
    clubs = Club.objects.all()
    student_requests = {
        jr.club_id: jr.status
        for jr in JoinRequest.objects.filter(student=request.user)
    }

    club_items = [
        {
            'club': club,
            'request_status': student_requests.get(club.id),
        }
        for club in clubs
    ]
    categories = sorted(clubs.values_list('category', flat=True).distinct())

    return render(
        request,
        'clubs/clubs.html',
        {
            'club_items': club_items,
            'categories': categories,
            'active_page': 'clubs',
            'is_club_admin': get_admin_profile(request.user) is not None,
        },
    )


@login_required
@require_POST
def join_club_view(request, club_id):
    club = get_object_or_404(Club, id=club_id)
    join_request, created = JoinRequest.objects.get_or_create(
        student=request.user,
        club=club,
    )

    if created:
        msg = f'Join request sent to {club.name}.'
    else:
        msg = f'You already have a {join_request.status.lower()} request for {club.name}.'

    if request.headers.get('X-Requested-With') == 'fetch':
        return JsonResponse(
            {
                'ok': True,
                'created': created,
                'status': join_request.status,
                'message': msg,
            }
        )

    messages.info(request, msg)
    return redirect('clubs')


@club_admin_required
def club_admin_dashboard_view(request):
    club = request.user.club_admin_profile.club
    join_requests = (
        JoinRequest.objects.filter(club=club)
        .select_related('student')
        .annotate(
            status_order=Case(
                When(status='Pending', then=0),
                When(status='Approved', then=1),
                default=2,
                output_field=IntegerField(),
            )
        )
        .order_by('status_order', '-created_at')
    )

    stats = {
        'pending': join_requests.filter(status='Pending').count(),
        'approved': join_requests.filter(status='Approved').count(),
        'events': Event.objects.filter(club=club).count(),
        'announcements': Announcement.objects.filter(club=club).count(),
    }

    return render(
        request,
        'clubs/club_admin_dashboard.html',
        {
            'club': club,
            'join_requests': join_requests,
            'stats': stats,
            'active_page': 'admin_requests',
            'is_club_admin': True,
        },
    )


@club_admin_required
@require_POST
def update_request_status_view(request, request_id, action):
    club = request.user.club_admin_profile.club
    if action not in ('approve', 'reject'):
        if request.headers.get('X-Requested-With') == 'fetch':
            return JsonResponse({'ok': False, 'message': 'Invalid action.'}, status=400)
        messages.error(request, 'Invalid action.')
        return redirect('club_admin_dashboard')

    join_request = get_object_or_404(JoinRequest, id=request_id, club=club)
    join_request.status = 'Approved' if action == 'approve' else 'Rejected'
    join_request.save(update_fields=['status'])

    msg = f"{join_request.student.username}'s request has been {join_request.status.lower()}."
    if request.headers.get('X-Requested-With') == 'fetch':
        return JsonResponse(
            {
                'ok': True,
                'status': join_request.status,
                'message': msg,
            }
        )

    messages.success(request, msg)
    return redirect('club_admin_dashboard')
