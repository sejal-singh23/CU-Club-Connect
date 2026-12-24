from datetime import date, time

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Club, Event, JoinRequest


class ConnectsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='teststudent',
            password='password123',
            first_name='Test',
        )
        self.club = Club.objects.create(
            name='Coding Club',
            category='Tech',
            description='Learn coding together.',
            coordinator='Dr. Smith',
            meeting_day='Wednesdays, 4 PM',
        )
        self.event = Event.objects.create(
            title='HTML Workshop',
            club=self.club,
            date=date(2027, 1, 15),
            time=time(14, 0),
            venue='Lab 101',
            description='Basics of HTML, CSS, and JS.',
        )

    def test_auth_required_for_clubs_and_events(self):
        self.assertRedirects(self.client.get(reverse('clubs')), f"{reverse('login')}?next={reverse('clubs')}")
        self.assertRedirects(self.client.get(reverse('events')), f"{reverse('login')}?next={reverse('events')}")

    def test_invalid_login_shows_error(self):
        response = self.client.post(reverse('login'), {'username': 'teststudent', 'password': 'wrong'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid username or password')

    def test_login_explore_and_join_flow(self):
        response = self.client.post(reverse('login'), {'username': 'teststudent', 'password': 'password123'})
        self.assertRedirects(response, reverse('clubs'))

        clubs_resp = self.client.get(reverse('clubs'))
        self.assertContains(clubs_resp, 'Coding Club')
        self.assertContains(clubs_resp, 'Request to Join')

        events_resp = self.client.get(reverse('events'))
        self.assertContains(events_resp, 'HTML Workshop')
        self.assertContains(events_resp, 'Lab 101')

        join_resp = self.client.post(
            reverse('join_club', args=[self.club.id]),
            headers={'X-Requested-With': 'fetch'},
        )
        self.assertEqual(join_resp.status_code, 200)
        self.assertEqual(join_resp.json()['status'], 'Pending')
        self.assertTrue(join_resp.json()['created'])
        self.assertEqual(JoinRequest.objects.filter(student=self.user, club=self.club).count(), 1)

        # Duplicate join request should not create a second row
        dup_resp = self.client.post(
            reverse('join_club', args=[self.club.id]),
            headers={'X-Requested-With': 'fetch'},
        )
        self.assertFalse(dup_resp.json()['created'])
        self.assertEqual(JoinRequest.objects.filter(student=self.user, club=self.club).count(), 1)

        clubs_after = self.client.get(reverse('clubs'))
        self.assertContains(clubs_after, 'Request Sent (Pending)')

        logout_resp = self.client.post(reverse('logout'))
        self.assertRedirects(logout_resp, reverse('login'))

    def test_student_registration_flow(self):
        # Mismatched passwords
        resp = self.client.post(
            reverse('register'),
            {
                'first_name': 'Riya',
                'username': 'riya01',
                'email': 'riya@cuclub.edu',
                'password': 'password123',
                'confirm_password': 'different',
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Passwords do not match.')

        # Duplicate username (case-insensitive)
        resp = self.client.post(
            reverse('register'),
            {
                'first_name': 'Dup',
                'username': 'TestStudent',
                'email': '',
                'password': 'password123',
                'confirm_password': 'password123',
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'already taken')

        # Valid registration logs in and redirects to clubs
        resp = self.client.post(
            reverse('register'),
            {
                'first_name': 'Riya',
                'username': 'riya01',
                'email': 'riya@cuclub.edu',
                'password': 'password123',
                'confirm_password': 'password123',
            },
        )
        self.assertRedirects(resp, reverse('clubs'))
        self.assertTrue(User.objects.filter(username='riya01', first_name='Riya').exists())

