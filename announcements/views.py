from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from accounts.decorators import club_admin_required, get_admin_profile
from clubs.models import Club

from .models import Announcement


@login_required
def announcements_view(request):
    announcements = Announcement.objects.select_related('club', 'created_by').all()
    clubs = Club.objects.all()

    return render(
        request,
        'announcements/announcements.html',
        {
            'announcements': announcements,
            'clubs': clubs,
            'active_page': 'announcements',
            'is_club_admin': get_admin_profile(request.user) is not None,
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
        'announcements/club_admin_announcements.html',
        {
            'club': club,
            'announcements': announcements,
            'error': error,
            'form_data': form_data,
            'active_page': 'admin_announcements',
            'is_club_admin': True,
        },
    )
