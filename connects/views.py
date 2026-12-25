from datetime import date, time
from functools import wraps

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Case, IntegerField, When
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Announcement, Club, ClubAdminProfile, Event, JoinRequest


def get_admin_profile(user):
    if not user.is_authenticated:
        return None
    try:
        return user.club_admin_profile
    except ClubAdminProfile.DoesNotExist:
        return None


def club_admin_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('club_admin_login')
        profile = get_admin_profile(request.user)
        if profile is None:
            messages.error(request, 'Access denied. Please login with a club admin account.')
            return redirect('clubs')
        return view_func(request, *args, **kwargs)

    return wrapper


def _redirect_for_user(user):
    if get_admin_profile(user) is not None:
        return redirect('club_admin_dashboard')
    return redirect('clubs')


def login_view(request):
    if request.user.is_authenticated:
        return _redirect_for_user(request.user)

    error = None
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return _redirect_for_user(user)
        error = 'Invalid username or password. Please try again.'

    return render(request, 'connects/login.html', {'error': error})


def register_view(request):
    if request.user.is_authenticated:
        return _redirect_for_user(request.user)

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


def club_admin_login_view(request):
    if request.user.is_authenticated:
        if get_admin_profile(request.user) is not None:
            return redirect('club_admin_dashboard')
        return redirect('clubs')

    error = None
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is None:
            error = 'Invalid username or password. Please try again.'
        elif get_admin_profile(user) is None:
            error = 'This account is not registered as a club admin. Please use student login.'
        else:
            login(request, user)
            return redirect('club_admin_dashboard')

    return render(request, 'connects/club_admin_login.html', {'error': error})


def club_admin_register_view(request):
    if request.user.is_authenticated:
        return _redirect_for_user(request.user)

    clubs = Club.objects.all()
    error = None
    form_data = {'first_name': '', 'username': '', 'email': '', 'club_id': ''}

    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        club_id = request.POST.get('club_id', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        form_data = {
            'first_name': first_name,
            'username': username,
            'email': email,
            'club_id': club_id,
        }

        club = Club.objects.filter(id=club_id).first() if club_id.isdigit() else None

        if not first_name or not username or not club_id or not password:
            error = 'Full name, username, club, and password are required.'
        elif club is None:
            error = 'Please select a valid club to manage.'
        elif User.objects.filter(username__iexact=username).exists():
            error = 'That username is already taken. Please choose another.'
        elif len(password) < 6:
            error = 'Password must be at least 6 characters long.'
        elif password != confirm_password:
            error = 'Passwords do not match.'
        else:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=first_name,
                )
                ClubAdminProfile.objects.create(user=user, club=club)
            login(request, user)
            messages.success(
                request,
                f'Welcome, {first_name}! You are now a club admin for {club.name}.',
            )
            return redirect('club_admin_dashboard')

    return render(
        request,
        'connects/club_admin_register.html',
        {'error': error, 'form_data': form_data, 'clubs': clubs},
    )


@require_POST
def logout_view(request):
    was_admin = get_admin_profile(request.user) is not None
    logout(request)
    if was_admin:
        return redirect('club_admin_login')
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
            'is_club_admin': get_admin_profile(request.user) is not None,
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
            'is_club_admin': get_admin_profile(request.user) is not None,
        },
    )


@login_required
def announcements_view(request):
    announcements = Announcement.objects.select_related('club', 'created_by').all()
    clubs = Club.objects.all()

    return render(
        request,
        'connects/announcements.html',
        {
            'announcements': announcements,
            'clubs': clubs,
            'active_page': 'announcements',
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
        'connects/club_admin_dashboard.html',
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


@club_admin_required
def club_admin_events_view(request):
    club = request.user.club_admin_profile.club
    error = None
    form_data = {'title': '', 'date': '', 'time': '', 'venue': '', 'description': ''}

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        date_str = request.POST.get('date', '').strip()
        time_str = request.POST.get('time', '').strip()
        venue = request.POST.get('venue', '').strip()
        description = request.POST.get('description', '').strip()

        form_data = {
            'title': title,
            'date': date_str,
            'time': time_str,
            'venue': venue,
            'description': description,
        }

        if not title or not date_str or not time_str or not venue or not description:
            error = 'All event fields are required.'
        else:
            try:
                parsed_date = date.fromisoformat(date_str)
                parsed_time = time.fromisoformat(time_str)
            except ValueError:
                error = 'Please enter a valid date and time.'
            else:
                Event.objects.create(
                    title=title,
                    club=club,
                    date=parsed_date,
                    time=parsed_time,
                    venue=venue,
                    description=description,
                )
                messages.success(request, f'Event "{title}" created successfully.')
                return redirect('club_admin_events')

    events = Event.objects.filter(club=club)
    return render(
        request,
        'connects/club_admin_events.html',
        {
            'club': club,
            'events': events,
            'error': error,
            'form_data': form_data,
            'active_page': 'admin_events',
            'is_club_admin': True,
        },
    )


@club_admin_required
def club_admin_announcements_view(request):
    club = request.user.club_admin_profile.club
    error = None
    form_data = {'title': '', 'message': ''}

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        message_text = request.POST.get('message', '').strip()
        form_data = {'title': title, 'message': message_text}

        if not title or not message_text:
            error = 'Both title and message are required.'
        else:
            Announcement.objects.create(
                title=title,
                club=club,
                message=message_text,
                created_by=request.user,
            )
            messages.success(request, f'Announcement "{title}" posted successfully.')
            return redirect('club_admin_announcements')

    announcements = Announcement.objects.filter(club=club)
    return render(
        request,
        'connects/club_admin_announcements.html',
        {
            'club': club,
            'announcements': announcements,
            'error': error,
            'form_data': form_data,
            'active_page': 'admin_announcements',
            'is_club_admin': True,
        },
    )


@login_required
def profile_view(request):
    admin_profile = get_admin_profile(request.user)
    context = {
        'active_page': 'profile',
        'is_club_admin': admin_profile is not None,
    }

    if admin_profile is not None:
        club = admin_profile.club
        club_requests = JoinRequest.objects.filter(club=club)
        context.update(
            {
                'club': club,
                'stats': {
                    'pending': club_requests.filter(status='Pending').count(),
                    'approved': club_requests.filter(status='Approved').count(),
                    'events': Event.objects.filter(club=club).count(),
                    'announcements': Announcement.objects.filter(club=club).count(),
                },
            }
        )
    else:
        join_requests = (
            JoinRequest.objects.filter(student=request.user)
            .select_related('club')
            .order_by('-created_at')
        )
        context.update(
            {
                'join_requests': join_requests,
                'stats': {
                    'total': join_requests.count(),
                    'approved': join_requests.filter(status='Approved').count(),
                    'pending': join_requests.filter(status='Pending').count(),
                },
            }
        )

    return render(request, 'connects/profile.html', context)
