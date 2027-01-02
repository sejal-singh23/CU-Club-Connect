from datetime import date, time

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from clubs.models import Club, ClubAdminProfile

from .models import Event, EventRegistration


class EventsTests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user(username='student1', password='password123')
        self.admin = User.objects.create_user(username='event_admin', password='password123')
        self.club = Club.objects.create(
            name='Coding Club',
            category='Tech',
            description='Learn coding.',
            coordinator='Dr. Smith',
            meeting_day='Wednesdays, 4 PM',
        )
        ClubAdminProfile.objects.create(user=self.admin, club=self.club)
        self.event = Event.objects.create(
            title='HTML Workshop',
            club=self.club,
            date=date(2027, 1, 15),
            time=time(14, 0),
            venue='Lab 101',
            description='Basics of web dev.',
        )

    def test_event_creation_and_registration_flow(self):
        other_club = Club.objects.create(
            name='Art Club',
            category='Arts',
            description='Painting.',
            coordinator='Ms. Sen',
            meeting_day='Saturdays',
        )
        other_event = Event.objects.create(
            title='Sketch Jam',
            club=other_club,
            date=date(2027, 3, 1),
            time=time(11, 0),
            venue='Studio 2',
            description='Bring sketchbooks.',
        )

        self.client.force_login(self.admin)
        # Blocked from another club's event registration page
        self.assertEqual(
            self.client.get(reverse('club_admin_event_registration', args=[other_event.id])).status_code,
            404,
        )

        # Enable registration with max_seats=1
        self.client.post(
            reverse('club_admin_event_registration', args=[self.event.id]),
            {
                'registration_enabled': 'on',
                'registration_deadline': '2027-01-14',
                'max_seats': '1',
                'registration_instructions': 'Bring your laptop.',
            },
        )

        # Create new event with registration enabled
        self.client.post(
            reverse('club_admin_events'),
            {
                'title': 'JS Lab',
                'venue': 'Lab 202',
                'date': '2027-02-20',
                'time': '10:00',
                'description': 'Interactive JS session.',
                'registration_enabled': 'on',
                'max_seats': '25',
            },
        )
        self.assertTrue(Event.objects.filter(title='JS Lab', registration_enabled=True).exists())
        self.client.logout()

        # Student registers and duplicate blocked
        self.client.force_login(self.student)
        self.assertContains(self.client.get(reverse('events')), 'Register to Attend')
        self.client.post(
            reverse('event_register', args=[self.event.id]),
            {'phone': '9998887776', 'notes': 'CSE 3rd Year'},
        )
        self.client.post(
            reverse('event_register', args=[self.event.id]),
            {'phone': '0000000000', 'notes': 'Dup'},
        )
        self.assertEqual(EventRegistration.objects.filter(event=self.event).count(), 1)
        self.assertContains(self.client.get(reverse('profile')), 'HTML Workshop')
        self.client.logout()

        # Second student blocked when full
        late = User.objects.create_user(username='late_student', password='password123')
        self.client.force_login(late)
        full_resp = self.client.post(
            reverse('event_register', args=[self.event.id]),
            {'phone': '1112223334', 'notes': 'Late'},
        )
        self.assertContains(full_resp, 'all seats for this event are filled')
