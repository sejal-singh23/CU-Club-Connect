from django.contrib import messages
from django.contrib.auth.models import User
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import superuser_required
from announcements.models import Announcement
from clubs.models import Club, ClubAdminProfile, JoinRequest
from events.models import Event


def _get_clubs_with_stats():
    clubs = Club.objects.annotate(
        admin_count=Count('admins', distinct=True),
        event_count=Count('events', distinct=True),
        announcement_count=Count('announcements', distinct=True),
    ).prefetch_related('admins__user')
    approved_counts = dict(
        JoinRequest.objects.filter(status='Approved')
        .values_list('club_id')
        .annotate(total=Count('id'))
    )
    items = []
    for club in clubs:
        items.append(
            {
                'club': club,
                'approved_members': approved_counts.get(club.id, 0),
                'admins': [profile.user for profile in club.admins.all()],
            }
        )
    return items


@superuser_required
def superuser_dashboard_view(request):
    club_items = _get_clubs_with_stats()
    stats = {
        'clubs': Club.objects.count(),
        'students': User.objects.filter(
            is_superuser=False, club_admin_profile__isnull=True
        ).count(),
        'club_admins': ClubAdminProfile.objects.count(),
        'events': Event.objects.count(),
        'announcements': Announcement.objects.count(),
        'pending_requests': JoinRequest.objects.filter(status='Pending').count(),
    }
    return render(
        request,
        'superuser_portal/dashboard.html',
        {
            'club_items': club_items,
            'stats': stats,
            'active_page': 'super_dashboard',
            'is_superuser_portal': True,
        },
    )


@superuser_required
def superuser_clubs_view(request):
    error = None
    form_data = {
        'name': '',
        'category': '',
        'coordinator': '',
        'meeting_day': '',
        'description': '',
    }

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        category = request.POST.get('category', '').strip()
        coordinator = request.POST.get('coordinator', '').strip()
        meeting_day = request.POST.get('meeting_day', '').strip()
        description = request.POST.get('description', '').strip()

        form_data = {
            'name': name,
            'category': category,
            'coordinator': coordinator,
            'meeting_day': meeting_day,
            'description': description,
        }

        valid_categories = {c[0] for c in Club.CATEGORY_CHOICES}
        if not name or not category or not coordinator or not meeting_day or not description:
            error = 'All club fields are required.'
        elif category not in valid_categories:
            error = 'Please select a valid category.'
        elif Club.objects.filter(name__iexact=name).exists():
            error = f'A club named "{name}" already exists.'
        else:
            Club.objects.create(
                name=name,
                category=category,
                coordinator=coordinator,
                meeting_day=meeting_day,
                description=description,
            )
            messages.success(request, f'Club "{name}" created successfully.')
            return redirect('superuser_clubs')

    return render(
        request,
        'superuser_portal/clubs.html',
        {
            'club_items': _get_clubs_with_stats(),
            'categories': [c[0] for c in Club.CATEGORY_CHOICES],
            'error': error,
            'form_data': form_data,
            'active_page': 'super_clubs',
            'is_superuser_portal': True,
        },
    )


@superuser_required
@require_POST
def superuser_delete_club_view(request, club_id):
    club = get_object_or_404(Club, id=club_id)
    club_name = club.name
    club.delete()
    messages.success(request, f'Club "{club_name}" has been deleted.')
    return redirect('superuser_clubs')


@superuser_required
def superuser_students_view(request):
    students = (
        User.objects.filter(is_superuser=False, club_admin_profile__isnull=True)
        .prefetch_related('join_requests__club', 'event_registrations')
        .order_by('username')
    )
    student_items = []
    for student in students:
        approved_clubs = [
            jr.club.name for jr in student.join_requests.all() if jr.status == 'Approved'
        ]
        pending_count = sum(
            1 for jr in student.join_requests.all() if jr.status == 'Pending'
        )
        student_items.append(
            {
                'student': student,
                'approved_clubs': approved_clubs,
                'pending_count': pending_count,
                'events_count': len(student.event_registrations.all()),
            }
        )

    return render(
        request,
        'superuser_portal/students.html',
        {
            'student_items': student_items,
            'active_page': 'super_students',
            'is_superuser_portal': True,
        },
    )


@superuser_required
@require_POST
def superuser_delete_student_view(request, student_id):
    student = get_object_or_404(
        User, id=student_id, is_superuser=False, club_admin_profile__isnull=True
    )
    username = student.username
    student.delete()
    messages.success(request, f'Student "@{username}" has been removed.')
    return redirect('superuser_students')


@superuser_required
def superuser_assign_view(request):
    error = None
    club_form = {
        'name': '',
        'category': '',
        'coordinator': '',
        'meeting_day': '',
        'description': '',
    }

    if request.method == 'POST':
        assign_type = request.POST.get('assign_type', '').strip()

        if assign_type == 'create_club':
            name = request.POST.get('name', '').strip()
            category = request.POST.get('category', '').strip()
            coordinator = request.POST.get('coordinator', '').strip()
            meeting_day = request.POST.get('meeting_day', '').strip()
            description = request.POST.get('description', '').strip()

            club_form = {
                'name': name,
                'category': category,
                'coordinator': coordinator,
                'meeting_day': meeting_day,
                'description': description,
            }

            valid_categories = {c[0] for c in Club.CATEGORY_CHOICES}
            if not name or not category or not coordinator or not meeting_day or not description:
                error = 'All club fields are required.'
            elif category not in valid_categories:
                error = 'Please select a valid category.'
            elif Club.objects.filter(name__iexact=name).exists():
                error = f'A club named "{name}" already exists.'
            else:
                Club.objects.create(
                    name=name,
                    category=category,
                    coordinator=coordinator,
                    meeting_day=meeting_day,
                    description=description,
                )
                messages.success(
                    request,
                    f'Club "{name}" created! You can now assign its head (club admin).',
                )
                return redirect('superuser_assign')

        elif assign_type == 'club_admin':
            user_id = request.POST.get('user_id', '').strip()
            club_id = request.POST.get('club_id', '').strip()

            target_user = (
                User.objects.filter(id=user_id, is_superuser=False).first()
                if user_id.isdigit()
                else None
            )
            club = Club.objects.filter(id=club_id).first() if club_id.isdigit() else None

            if target_user is None or club is None:
                messages.error(request, 'Please select both a valid user and club.')
            else:
                ClubAdminProfile.objects.update_or_create(
                    user=target_user,
                    defaults={'club': club},
                )
                messages.success(
                    request,
                    f'Assigned "@{target_user.username}" as Club Head (Admin) of {club.name}.',
                )
            return redirect('superuser_assign')

        else:
            messages.error(
                request,
                'Club members are managed by club admins. Super users can only create clubs and assign club heads.',
            )
            return redirect('superuser_assign')

    clubs = Club.objects.all()
    all_non_superusers = User.objects.filter(is_superuser=False).order_by('username')
    admin_profiles = ClubAdminProfile.objects.select_related('user', 'club').order_by(
        'club__name', 'user__username'
    )

    return render(
        request,
        'superuser_portal/assign.html',
        {
            'clubs': clubs,
            'categories': [c[0] for c in Club.CATEGORY_CHOICES],
            'club_form': club_form,
            'error': error,
            'all_non_superusers': all_non_superusers,
            'admin_profiles': admin_profiles,
            'active_page': 'super_assign',
            'is_superuser_portal': True,
        },
    )


@superuser_required
@require_POST
def superuser_remove_admin_view(request, profile_id):
    profile = get_object_or_404(ClubAdminProfile, id=profile_id)
    username = profile.user.username
    club_name = profile.club.name
    profile.delete()
    messages.success(
        request,
        f'Removed "@{username}" as Club Admin of {club_name}.',
    )
    return redirect('superuser_assign')


@superuser_required
def superuser_announcements_view(request):
    clubs = Club.objects.all()
    error = None
    form_data = {'club_id': '', 'title': '', 'message': ''}

    if request.method == 'POST':
        club_id = request.POST.get('club_id', '').strip()
        title = request.POST.get('title', '').strip()
        message_text = request.POST.get('message', '').strip()
        form_data = {'club_id': club_id, 'title': title, 'message': message_text}

        club = Club.objects.filter(id=club_id).first() if club_id.isdigit() else None
        if not club or not title or not message_text:
            error = 'Club, title, and message are all required.'
        else:
            Announcement.objects.create(
                club=club,
                title=title,
                message=message_text,
                created_by=request.user,
            )
            messages.success(request, f'Announcement "{title}" posted for {club.name}.')
            return redirect('superuser_announcements')

    announcements = Announcement.objects.select_related('club', 'created_by').all()
    return render(
        request,
        'superuser_portal/announcements.html',
        {
            'clubs': clubs,
            'announcements': announcements,
            'error': error,
            'form_data': form_data,
            'active_page': 'super_announcements',
            'is_superuser_portal': True,
        },
    )


@superuser_required
@require_POST
def superuser_delete_announcement_view(request, announcement_id):
    announcement = get_object_or_404(Announcement, id=announcement_id)
    title = announcement.title
    announcement.delete()
    messages.success(request, f'Announcement "{title}" deleted.')
    return redirect('superuser_announcements')
