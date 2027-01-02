import os

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from announcements.models import Announcement
from clubs.models import Club, ClubAdminProfile, JoinRequest
from events.models import Event, EventRegistration

from .decorators import get_admin_profile, redirect_for_user
from .models import UserProfile

ALLOWED_PHOTO_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.webp'}
MAX_PHOTO_SIZE = 5 * 1024 * 1024  # 5 MB


def _validate_profile_photo(uploaded_file):
    ext = os.path.splitext(uploaded_file.name)[1].lower()
    if ext not in ALLOWED_PHOTO_EXTENSIONS:
        return 'Please upload a JPG, PNG, GIF, or WEBP image.'
    if uploaded_file.size > MAX_PHOTO_SIZE:
        return 'Profile photo must be smaller than 5 MB.'

    header = uploaded_file.read(16)
    uploaded_file.seek(0)
    is_valid_image = (
        header.startswith(b'\xff\xd8\xff')
        or header.startswith(b'\x89PNG\r\n\x1a\n')
        or header.startswith((b'GIF87a', b'GIF89a'))
        or (len(header) >= 12 and header[:4] == b'RIFF' and header[8:12] == b'WEBP')
    )
    if not is_valid_image:
        return 'Uploaded file does not appear to be a valid image.'
    return None


def login_view(request):
    if request.user.is_authenticated:
        return redirect_for_user(request.user)

    error = None
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect_for_user(user)
        error = 'Invalid username or password. Please try again.'

    return render(request, 'accounts/login.html', {'error': error})


def register_view(request):
    if request.user.is_authenticated:
        return redirect_for_user(request.user)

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
        'accounts/register.html',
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

    return render(request, 'accounts/club_admin_login.html', {'error': error})


def club_admin_register_view(request):
    if request.user.is_authenticated:
        return redirect_for_user(request.user)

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
        'accounts/club_admin_register.html',
        {'error': error, 'form_data': form_data, 'clubs': clubs},
    )


def superuser_login_view(request):
    if request.user.is_authenticated:
        if request.user.is_superuser:
            return redirect('superuser_dashboard')
        return redirect_for_user(request.user)

    error = None
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is None:
            error = 'Invalid username or password. Please try again.'
        elif not user.is_superuser:
            error = 'This account does not have super user access.'
        else:
            login(request, user)
            return redirect('superuser_dashboard')

    return render(request, 'accounts/superuser_login.html', {'error': error})


def superuser_register_view(request):
    if request.user.is_authenticated:
        return redirect_for_user(request.user)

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
            user = User.objects.create_superuser(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
            )
            login(request, user)
            messages.success(
                request,
                f'Welcome, {first_name}! Your super user account has been created.',
            )
            return redirect('superuser_dashboard')

    return render(
        request,
        'accounts/superuser_register.html',
        {'error': error, 'form_data': form_data},
    )


@require_POST
def logout_view(request):
    was_super = request.user.is_superuser
    was_admin = get_admin_profile(request.user) is not None
    logout(request)
    if was_super:
        return redirect('superuser_login')
    if was_admin:
        return redirect('club_admin_login')
    return redirect('login')


@login_required
def profile_view(request):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    admin_profile = get_admin_profile(request.user)
    is_super = request.user.is_superuser
    is_admin = (not is_super) and (admin_profile is not None)

    context = {
        'user_profile': user_profile,
        'active_page': 'profile',
        'is_club_admin': is_admin,
        'is_superuser_portal': is_super,
    }

    if is_super:
        context.update(
            {
                'role_label': 'Super User',
                'stats': {
                    'clubs': Club.objects.count(),
                    'students': User.objects.filter(
                        is_superuser=False, club_admin_profile__isnull=True
                    ).count(),
                    'club_admins': ClubAdminProfile.objects.count(),
                    'announcements': Announcement.objects.count(),
                },
            }
        )
    elif is_admin:
        club = admin_profile.club
        club_requests = JoinRequest.objects.filter(club=club)
        context.update(
            {
                'role_label': 'Club Admin',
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
        event_registrations = (
            EventRegistration.objects.filter(student=request.user)
            .select_related('event', 'event__club')
            .order_by('-created_at')
        )
        context.update(
            {
                'role_label': 'Student',
                'join_requests': join_requests,
                'event_registrations': event_registrations,
                'stats': {
                    'total': join_requests.count(),
                    'approved': join_requests.filter(status='Approved').count(),
                    'pending': join_requests.filter(status='Pending').count(),
                    'events_registered': event_registrations.count(),
                },
            }
        )

    return render(request, 'accounts/profile.html', context)


@login_required
def edit_profile_view(request):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    admin_profile = get_admin_profile(request.user)
    is_super = request.user.is_superuser
    is_admin = (not is_super) and (admin_profile is not None)
    error = None

    form_data = {
        'first_name': request.user.first_name,
        'last_name': request.user.last_name,
        'email': request.user.email,
        'phone': user_profile.phone,
        'department': user_profile.department,
        'year_or_designation': user_profile.year_or_designation,
        'bio': user_profile.bio,
    }

    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        department = request.POST.get('department', '').strip()
        year_or_designation = request.POST.get('year_or_designation', '').strip()
        bio = request.POST.get('bio', '').strip()
        photo = request.FILES.get('photo')

        form_data = {
            'first_name': first_name,
            'last_name': last_name,
            'email': email,
            'phone': phone,
            'department': department,
            'year_or_designation': year_or_designation,
            'bio': bio,
        }

        if not first_name:
            error = 'First name is required.'
        elif photo:
            error = _validate_profile_photo(photo)

        if not error:
            request.user.first_name = first_name
            request.user.last_name = last_name
            request.user.email = email
            request.user.save(update_fields=['first_name', 'last_name', 'email'])

            user_profile.phone = phone
            user_profile.department = department
            user_profile.year_or_designation = year_or_designation
            user_profile.bio = bio

            if photo:
                if user_profile.photo:
                    user_profile.photo.delete(save=False)
                user_profile.photo = photo

            user_profile.save()
            messages.success(request, 'Your profile has been updated.')
            return redirect('profile')

    return render(
        request,
        'accounts/profile_edit.html',
        {
            'user_profile': user_profile,
            'form_data': form_data,
            'error': error,
            'role_label': 'Super User' if is_super else ('Club Admin' if is_admin else 'Student'),
            'active_page': 'profile',
            'is_club_admin': is_admin,
            'is_superuser_portal': is_super,
        },
    )


@login_required
@require_POST
def remove_profile_photo_view(request):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if user_profile.photo:
        user_profile.photo.delete(save=False)
        user_profile.photo = None
        user_profile.save(update_fields=['photo', 'updated_at'])
        messages.success(request, 'Profile photo removed.')
    return redirect('edit_profile')
