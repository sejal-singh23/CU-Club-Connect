from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import club_admin_required, get_admin_profile
from clubs.models import JoinRequest

from .models import Notification


@login_required
def notifications_view(request):
    notifications = Notification.objects.filter(
        recipient=request.user
    ).select_related('club')
    unread_count = notifications.filter(is_read=False).count()

    return render(
        request,
        'notifications/notifications.html',
        {
            'notifications': notifications,
            'unread_count': unread_count,
            'active_page': 'notifications',
            'is_club_admin': get_admin_profile(request.user) is not None,
        },
    )


@login_required
@require_POST
def mark_notification_read_view(request, notification_id):
    notification = get_object_or_404(
        Notification, id=notification_id, recipient=request.user
    )
    if not notification.is_read:
        notification.is_read = True
        notification.save(update_fields=['is_read'])
    return redirect('notifications')


@login_required
@require_POST
def mark_all_notifications_read_view(request):
    Notification.objects.filter(recipient=request.user, is_read=False).update(
        is_read=True
    )
    messages.success(request, 'All notifications marked as read.')
    return redirect('notifications')


@club_admin_required
def club_admin_notifications_view(request):
    club = request.user.club_admin_profile.club
    students = User.objects.filter(
        club_admin_profile__isnull=True, is_superuser=False
    ).order_by('username')
    approved_member_ids = list(
        JoinRequest.objects.filter(club=club, status='Approved').values_list(
            'student_id', flat=True
        )
    )

    error = None
    form_data = {'target': 'approved_members', 'title': '', 'message': ''}

    if request.method == 'POST':
        target = request.POST.get('target', '').strip()
        title = request.POST.get('title', '').strip()
        message_text = request.POST.get('message', '').strip()
        form_data = {'target': target, 'title': title, 'message': message_text}

        if not title or not message_text:
            error = 'Both title and message are required.'
        else:
            recipients = []
            if target == 'approved_members':
                recipients = list(User.objects.filter(id__in=approved_member_ids))
                if not recipients:
                    error = 'There are no approved members in your club yet. Choose "All Students" or a specific student.'
            elif target == 'all_students':
                recipients = list(students)
                if not recipients:
                    error = 'No students are registered yet.'
            elif target.startswith('user:') and target[5:].isdigit():
                student = students.filter(id=int(target[5:])).first()
                if student is None:
                    error = 'Please select a valid student recipient.'
                else:
                    recipients = [student]
            else:
                error = 'Please select who should receive this notification.'

            if not error and recipients:
                Notification.objects.bulk_create(
                    [
                        Notification(
                            club=club,
                            recipient=student,
                            title=title,
                            message=message_text,
                            created_by=request.user,
                        )
                        for student in recipients
                    ]
                )
                messages.success(
                    request,
                    f'Notification "{title}" sent to {len(recipients)} student(s).',
                )
                return redirect('club_admin_notifications')

    sent_notifications = Notification.objects.filter(club=club).select_related(
        'recipient'
    )[:50]
    return render(
        request,
        'notifications/club_admin_notifications.html',
        {
            'club': club,
            'students': students,
            'approved_member_count': len(approved_member_ids),
            'sent_notifications': sent_notifications,
            'error': error,
            'form_data': form_data,
            'active_page': 'admin_notifications',
            'is_club_admin': True,
        },
    )
