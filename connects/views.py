from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Club, Event, JoinRequest


def login_view(request):
    if request.user.is_authenticated:
        return redirect('clubs')

    error = None
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('clubs')
        error = 'Invalid username or password. Please try again.'

    return render(request, 'connects/login.html', {'error': error})


def register_view(request):
    if request.user.is_authenticated:
        return redirect('clubs')

    error = None
    form_data = {'first_name': '', 'username': '', 'email': ''}

    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        form_data = {'first_name': first_name, 'username': username, 'email': email}

        if not first_name or not username or not password:
            error = 'Full name, username, and password are required.'
        elif User.objects.filter(username__iexact=username).exists():
            error = 'That username is already taken. Please choose another.'
        elif len(password) < 6:
            error = 'Password must be at least 6 characters long.'
        elif password != confirm_password:
            error = 'Passwords do not match.'
        else:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
            )
            login(request, user)
            messages.success(request, f'Welcome, {first_name}! Your account has been created.')
            return redirect('clubs')

    return render(
        request,
        'connects/register.html',
        {'error': error, 'form_data': form_data},
    )


@require_POST
def logout_view(request):
    logout(request)
    return redirect('login')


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
        'connects/clubs.html',
        {
            'club_items': club_items,
            'categories': categories,
            'active_page': 'clubs',
        },
    )


@login_required
def events_view(request):
    events = Event.objects.select_related('club').all()
    clubs = Club.objects.all()

    return render(
        request,
        'connects/events.html',
        {
            'events': events,
            'clubs': clubs,
            'active_page': 'events',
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
