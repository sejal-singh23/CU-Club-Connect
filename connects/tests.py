from datetime import date, time

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import (
    Announcement,
    Club,
    ClubAdminProfile,
    Event,
    EventRegistration,
    JoinRequest,
    Notification,
)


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

    def test_club_admin_auth_and_management(self):
        other_club = Club.objects.create(
            name='Music Club',
            category='Cultural',
            description='Jam sessions and live shows.',
            coordinator='Prof. Rao',
            meeting_day='Fridays, 5 PM',
        )

        # Student cannot access club admin dashboard
        self.client.force_login(self.user)
        resp = self.client.get(reverse('club_admin_dashboard'))
        self.assertRedirects(resp, reverse('clubs'))
        self.client.logout()

        # Student account rejected on club admin login page
        resp = self.client.post(
            reverse('club_admin_login'),
            {'username': 'teststudent', 'password': 'password123'},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'not registered as a club admin')

        # Club admin registration
        resp = self.client.post(
            reverse('club_admin_register'),
            {
                'first_name': 'AdminUser',
                'username': 'coding_admin',
                'email': 'admin@cuclub.edu',
                'club_id': str(self.club.id),
                'password': 'password123',
                'confirm_password': 'password123',
            },
        )
        self.assertRedirects(resp, reverse('club_admin_dashboard'))
        self.assertTrue(
            ClubAdminProfile.objects.filter(user__username='coding_admin', club=self.club).exists()
        )

        # Create join requests for both clubs
        own_req = JoinRequest.objects.create(student=self.user, club=self.club)
        other_req = JoinRequest.objects.create(student=self.user, club=other_club)

        # Dashboard shows own club request, not other club request
        dash = self.client.get(reverse('club_admin_dashboard'))
        self.assertContains(dash, 'teststudent')
        self.assertNotContains(dash, 'Music Club')

        # Approve own request
        approve_resp = self.client.post(
            reverse('update_request_status', args=[own_req.id, 'approve'])
        )
        self.assertRedirects(approve_resp, reverse('club_admin_dashboard'))
        own_req.refresh_from_db()
        self.assertEqual(own_req.status, 'Approved')

        # Cannot modify another club's request
        cross_resp = self.client.post(
            reverse('update_request_status', args=[other_req.id, 'approve'])
        )
        self.assertEqual(cross_resp.status_code, 404)
        other_req.refresh_from_db()
        self.assertEqual(other_req.status, 'Pending')

        # Create event as club admin
        event_resp = self.client.post(
            reverse('club_admin_events'),
            {
                'title': 'Django Meetup',
                'venue': 'Room 204',
                'date': '2027-02-10',
                'time': '15:30',
                'description': 'Hands-on backend session.',
            },
        )
        self.assertRedirects(event_resp, reverse('club_admin_events'))
        self.assertTrue(Event.objects.filter(title='Django Meetup', club=self.club).exists())

        # Post announcement as club admin
        ann_resp = self.client.post(
            reverse('club_admin_announcements'),
            {
                'title': 'Session Moved',
                'message': 'Friday meetup is now in Lab 102.',
            },
        )
        self.assertRedirects(ann_resp, reverse('club_admin_announcements'))
        self.assertTrue(
            Announcement.objects.filter(title='Session Moved', club=self.club).exists()
        )

        # Logout redirects club admin to club admin login
        logout_resp = self.client.post(reverse('logout'))
        self.assertRedirects(logout_resp, reverse('club_admin_login'))

        # Student sees created event and announcement
        self.client.force_login(self.user)
        events_resp = self.client.get(reverse('events'))
        self.assertContains(events_resp, 'Django Meetup')
        ann_page = self.client.get(reverse('announcements'))
        self.assertContains(ann_page, 'Session Moved')
        self.assertContains(ann_page, 'Friday meetup is now in Lab 102.')

    def test_student_and_club_admin_profile_pages(self):
        # Unauthenticated users redirected to login
        self.assertRedirects(
            self.client.get(reverse('profile')),
            f"{reverse('login')}?next={reverse('profile')}",
        )

        # Student profile displays account details and club requests
        JoinRequest.objects.create(student=self.user, club=self.club, status='Approved')
        self.client.force_login(self.user)
        student_profile = self.client.get(reverse('profile'))
        self.assertEqual(student_profile.status_code, 200)
        self.assertContains(student_profile, 'Student')
        self.assertContains(student_profile, '@teststudent')
        self.assertContains(student_profile, 'My Club Requests')
        self.assertContains(student_profile, 'Coding Club')
        self.assertContains(student_profile, 'Approved')
        self.client.logout()

        # Club admin profile displays admin role, managed club, and stats
        admin_user = User.objects.create_user(
            username='profadmin',
            password='password123',
            first_name='Meera',
            email='meera@cuclub.edu',
        )
        ClubAdminProfile.objects.create(user=admin_user, club=self.club)
        self.client.force_login(admin_user)
        admin_profile = self.client.get(reverse('profile'))
        self.assertEqual(admin_profile.status_code, 200)
        self.assertContains(admin_profile, 'Club Admin')
        self.assertContains(admin_profile, 'meera@cuclub.edu')
        self.assertContains(admin_profile, 'Managed Club')
        self.assertContains(admin_profile, 'Coding Club')
        self.assertContains(admin_profile, 'Dr. Smith')

    def test_notifications_flow(self):
        other_student = User.objects.create_user(
            username='student_two',
            password='password123',
            first_name='Kabir',
        )
        admin_user = User.objects.create_user(
            username='notif_admin',
            password='password123',
            first_name='Neha',
        )
        ClubAdminProfile.objects.create(user=admin_user, club=self.club)
        JoinRequest.objects.create(student=self.user, club=self.club, status='Approved')

        # Club admin sends to approved members (only teststudent)
        self.client.force_login(admin_user)
        resp = self.client.post(
            reverse('club_admin_notifications'),
            {
                'target': 'approved_members',
                'title': 'Team Sync',
                'message': 'Meeting starts at 4 PM sharp.',
            },
        )
        self.assertRedirects(resp, reverse('club_admin_notifications'))
        self.assertEqual(Notification.objects.filter(recipient=self.user).count(), 1)
        self.assertEqual(Notification.objects.filter(recipient=other_student).count(), 0)

        # Club admin sends to all students
        self.client.post(
            reverse('club_admin_notifications'),
            {
                'target': 'all_students',
                'title': 'Hackathon Open',
                'message': 'Register this week!',
            },
        )
        self.assertEqual(Notification.objects.filter(recipient=self.user).count(), 2)
        self.assertEqual(Notification.objects.filter(recipient=other_student).count(), 1)
        self.client.logout()

        # Student sees unread count badge, reads one, then marks all read
        self.client.force_login(self.user)
        clubs_page = self.client.get(reverse('clubs'))
        self.assertEqual(clubs_page.context['unread_notifications_count'], 2)
        notif_page = self.client.get(reverse('notifications'))
        self.assertContains(notif_page, 'Team Sync')
        self.assertContains(notif_page, 'Hackathon Open')

        first_notif = Notification.objects.get(recipient=self.user, title='Team Sync')
        self.client.post(reverse('mark_notification_read', args=[first_notif.id]))
        first_notif.refresh_from_db()
        self.assertTrue(first_notif.is_read)

        self.client.post(reverse('mark_all_notifications_read'))
        self.assertEqual(
            Notification.objects.filter(recipient=self.user, is_read=False).count(), 0
        )

    def test_event_registration_flow(self):
        other_club = Club.objects.create(
            name='Art Club',
            category='Arts',
            description='Painting and sketching.',
            coordinator='Ms. Sen',
            meeting_day='Saturdays, 11 AM',
        )
        other_event = Event.objects.create(
            title='Sketch Jam',
            club=other_club,
            date=date(2027, 3, 1),
            time=time(11, 0),
            venue='Studio 2',
            description='Bring sketchbooks.',
        )
        admin_user = User.objects.create_user(
            username='event_admin',
            password='password123',
            first_name='Rohan',
        )
        ClubAdminProfile.objects.create(user=admin_user, club=self.club)

        # Club admin cannot manage another club's event registration page
        self.client.force_login(admin_user)
        cross_resp = self.client.get(
            reverse('club_admin_event_registration', args=[other_event.id])
        )
        self.assertEqual(cross_resp.status_code, 404)

        # Club admin enables registration on existing event with max_seats=1
        save_resp = self.client.post(
            reverse('club_admin_event_registration', args=[self.event.id]),
            {
                'registration_enabled': 'on',
                'registration_deadline': '2027-01-14',
                'max_seats': '1',
                'registration_instructions': 'Bring your laptop.',
            },
        )
        self.assertRedirects(
            save_resp, reverse('club_admin_event_registration', args=[self.event.id])
        )
        self.event.refresh_from_db()
        self.assertTrue(self.event.registration_enabled)
        self.assertEqual(self.event.max_seats, 1)

        # Club admin can also create a new event with registration enabled
        create_resp = self.client.post(
            reverse('club_admin_events'),
            {
                'title': 'JS Lab',
                'venue': 'Lab 202',
                'date': '2027-02-20',
                'time': '10:00',
                'description': 'Interactive JS session.',
                'registration_enabled': 'on',
                'max_seats': '25',
                'registration_instructions': 'ID card required.',
            },
        )
        self.assertRedirects(create_resp, reverse('club_admin_events'))
        self.assertTrue(
            Event.objects.filter(title='JS Lab', registration_enabled=True, max_seats=25).exists()
        )
        self.client.logout()

        # Student sees Register to Attend and registers for the event
        self.client.force_login(self.user)
        events_page = self.client.get(reverse('events'))
        self.assertContains(events_page, 'Register to Attend')

        reg_resp = self.client.post(
            reverse('event_register', args=[self.event.id]),
            {'phone': '9998887776', 'notes': 'CSE 3rd Year'},
        )
        self.assertRedirects(reg_resp, reverse('event_register', args=[self.event.id]))
        self.assertEqual(
            EventRegistration.objects.filter(event=self.event, student=self.user).count(), 1
        )

        # Duplicate registration blocked
        self.client.post(
            reverse('event_register', args=[self.event.id]),
            {'phone': '0000000000', 'notes': 'Again'},
        )
        self.assertEqual(
            EventRegistration.objects.filter(event=self.event, student=self.user).count(), 1
        )

        # Student profile lists the registered event
        profile_page = self.client.get(reverse('profile'))
        self.assertContains(profile_page, 'My Registered Events')
        self.assertContains(profile_page, 'HTML Workshop')
        self.client.logout()

        # Another student blocked because max_seats=1 is full
        second_student = User.objects.create_user(
            username='late_student', password='password123'
        )
        self.client.force_login(second_student)
        full_resp = self.client.post(
            reverse('event_register', args=[self.event.id]),
            {'phone': '1112223334', 'notes': 'Late'},
        )
        self.assertEqual(full_resp.status_code, 200)
        self.assertContains(full_resp, 'all seats for this event are filled')
        self.assertEqual(EventRegistration.objects.filter(event=self.event).count(), 1)

        # Club admin sees the registered student on the management page
        self.client.force_login(admin_user)
        mgmt_page = self.client.get(
            reverse('club_admin_event_registration', args=[self.event.id])
        )
        self.assertContains(mgmt_page, '9998887776')
        self.assertContains(mgmt_page, 'CSE 3rd Year')

