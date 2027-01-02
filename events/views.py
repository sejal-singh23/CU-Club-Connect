from datetime import date, time

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import club_admin_required, get_admin_profile
from clubs.models import Club

from .models import Event, EventRegistration


def _parse_registration_fields(post_data):
    registration_enabled = post_data.get('registration_enabled') == 'on'
    deadline_str = post_data.get('registration_deadline', '').strip()
    max_seats_str = post_data.get('max_seats', '').strip()
    instructions = post_data.get('registration_instructions', '').strip()

    parsed_deadline = None
    if deadline_str:
        parsed_deadline = date.fromisoformat(deadline_str)

    parsed_max_seats = None
    if max_seats_str:
        parsed_max_seats = int(max_seats_str)
        if parsed_max_seats < 1:
            raise ValueError('Max seats must be at least 1.')

    return registration_enabled, parsed_deadline, parsed_max_seats, instructions


def _event_registration_state(event, registration_count):
    today = date.today()
    deadline_passed = bool(
        event.registration_deadline and today > event.registration_deadline
    )
    seats_left = None
    is_full = False
    if event.max_seats is not None:
        seats_left = max(0, event.max_seats - registration_count)
        is_full = registration_count >= event.max_seats
    can_register = event.registration_enabled and not deadline_passed and not is_full
    return {
        'registration_count': registration_count,
        'seats_left': seats_left,
        'is_full': is_full,
        'deadline_passed': deadline_passed,
        'can_register': can_register,
    }


@login_required
def events_view(request):
    events = Event.objects.select_related('club').annotate(
        registration_count=Count('registrations')
    )
    clubs = Club.objects.all()
    registered_event_ids = set(
        EventRegistration.objects.filter(student=request.user).values_list(
            'event_id', flat=True
        )
    )

    event_items = []
    for event in events:
        state = _event_registration_state(event, event.registration_count)
        state['event'] = event
        state['is_registered'] = event.id in registered_event_ids
        event_items.append(state)

    return render(
        request,
        'events/events.html',
        {
            'event_items': event_items,
            'clubs': clubs,
            'active_page': 'events',
            'is_club_admin': get_admin_profile(request.user) is not None,
        },
    )


@login_required
def event_register_view(request, event_id):
    event = get_object_or_404(Event.objects.select_related('club'), id=event_id)
    existing_registration = EventRegistration.objects.filter(
        event=event, student=request.user
    ).first()
    registration_count = EventRegistration.objects.filter(event=event).count()
    state = _event_registration_state(event, registration_count)

    error = None
    form_data = {'phone': '', 'notes': ''}

    if request.method == 'POST':
        phone = request.POST.get('phone', '').strip()
        notes = request.POST.get('notes', '').strip()
        form_data = {'phone': phone, 'notes': notes}

        if existing_registration is not None:
            messages.info(request, 'You are already registered for this event.')
            return redirect('event_register', event_id=event.id)
        if not event.registration_enabled:
            error = 'Registration is currently closed for this event.'
        elif state['deadline_passed']:
            error = 'The registration deadline for this event has passed.'
        elif state['is_full']:
            error = 'Sorry, all seats for this event are filled.'
        else:
            EventRegistration.objects.create(
                event=event,
                student=request.user,
                phone=phone,
                notes=notes,
            )
            messages.success(request, f'You are registered for "{event.title}"!')
            return redirect('event_register', event_id=event.id)

    return render(
        request,
        'events/event_register.html',
        {
            'event': event,
            'existing_registration': existing_registration,
            'state': state,
            'error': error,
            'form_data': form_data,
            'active_page': 'events',
            'is_club_admin': get_admin_profile(request.user) is not None,
        },
    )


@club_admin_required
def club_admin_events_view(request):
    club = request.user.club_admin_profile.club
    error = None
    form_data = {
        'title': '',
        'date': '',
        'time': '',
        'venue': '',
        'description': '',
        'registration_enabled': False,
        'registration_deadline': '',
        'max_seats': '',
        'registration_instructions': '',
    }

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
            'registration_enabled': request.POST.get('registration_enabled') == 'on',
            'registration_deadline': request.POST.get('registration_deadline', '').strip(),
            'max_seats': request.POST.get('max_seats', '').strip(),
            'registration_instructions': request.POST.get(
                'registration_instructions', ''
            ).strip(),
        }

        if not title or not date_str or not time_str or not venue or not description:
            error = 'Title, date, time, venue, and description are required.'
        else:
            try:
                parsed_date = date.fromisoformat(date_str)
                parsed_time = time.fromisoformat(time_str)
                (
                    registration_enabled,
                    parsed_deadline,
                    parsed_max_seats,
                    instructions,
                ) = _parse_registration_fields(request.POST)
            except ValueError as exc:
                error = str(exc) or 'Please enter valid date, time, and seat values.'
            else:
                Event.objects.create(
                    title=title,
                    club=club,
                    date=parsed_date,
                    time=parsed_time,
                    venue=venue,
                    description=description,
                    registration_enabled=registration_enabled,
                    registration_deadline=parsed_deadline,
                    max_seats=parsed_max_seats,
                    registration_instructions=instructions,
                )
                messages.success(request, f'Event "{title}" created successfully.')
                return redirect('club_admin_events')

    events = Event.objects.filter(club=club).annotate(
        registration_count=Count('registrations')
    )
    return render(
        request,
        'events/club_admin_events.html',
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
def club_admin_event_registration_view(request, event_id):
    club = request.user.club_admin_profile.club
    event = get_object_or_404(Event, id=event_id, club=club)
    error = None

    if request.method == 'POST':
        try:
            (
                registration_enabled,
                parsed_deadline,
                parsed_max_seats,
                instructions,
            ) = _parse_registration_fields(request.POST)
        except ValueError as exc:
            error = str(exc) or 'Please enter valid deadline and seat values.'
        else:
            event.registration_enabled = registration_enabled
            event.registration_deadline = parsed_deadline
            event.max_seats = parsed_max_seats
            event.registration_instructions = instructions
            event.save(
                update_fields=[
                    'registration_enabled',
                    'registration_deadline',
                    'max_seats',
                    'registration_instructions',
                ]
            )
            status_label = 'opened' if registration_enabled else 'closed'
            messages.success(
                request,
                f'Registration settings updated ({status_label}) for "{event.title}".',
            )
            return redirect('club_admin_event_registration', event_id=event.id)

    registrations = EventRegistration.objects.filter(event=event).select_related(
        'student'
    )
    return render(
        request,
        'events/club_admin_event_registration.html',
        {
            'club': club,
            'event': event,
            'registrations': registrations,
            'error': error,
            'active_page': 'admin_events',
            'is_club_admin': True,
        },
    )
