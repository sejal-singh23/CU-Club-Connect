from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Club, ClubAdminProfile, JoinRequest


class ClubsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='student1', password='password123')
        self.club = Club.objects.create(
            name='Coding Club',
            category='Tech',
            description='Learn coding together.',
            coordinator='Dr. Smith',
            meeting_day='Wednesdays, 4 PM',
        )
        self.other_club = Club.objects.create(
            name='Music Club',
            category='Cultural',
            description='Live music.',
            coordinator='Prof. Rao',
            meeting_day='Fridays, 5 PM',
        )

    def test_auth_required_for_clubs(self):
        self.assertRedirects(
            self.client.get(reverse('clubs')),
            f"{reverse('login')}?next={reverse('clubs')}",
        )

    def test_explore_and_join_request_flow(self):
        self.client.force_login(self.user)
        self.assertContains(self.client.get(reverse('clubs')), 'Coding Club')

        join_resp = self.client.post(
            reverse('join_club', args=[self.club.id]),
            headers={'X-Requested-With': 'fetch'},
        )
        self.assertEqual(join_resp.json()['status'], 'Pending')
        self.assertTrue(join_resp.json()['created'])

        dup_resp = self.client.post(
            reverse('join_club', args=[self.club.id]),
            headers={'X-Requested-With': 'fetch'},
        )
        self.assertFalse(dup_resp.json()['created'])
        self.assertContains(self.client.get(reverse('clubs')), 'Request Sent (Pending)')

    def test_club_admin_request_approval_and_isolation(self):
        admin_user = User.objects.create_user(username='coding_admin', password='password123')
        ClubAdminProfile.objects.create(user=admin_user, club=self.club)

        own_req = JoinRequest.objects.create(student=self.user, club=self.club)
        other_req = JoinRequest.objects.create(student=self.user, club=self.other_club)

        # Student cannot open admin dashboard
        self.client.force_login(self.user)
        self.assertRedirects(self.client.get(reverse('club_admin_dashboard')), reverse('clubs'))
        self.client.logout()

        # Admin approves own club request, blocked from other club
        self.client.force_login(admin_user)
        self.assertContains(self.client.get(reverse('club_admin_dashboard')), 'student1')
        self.client.post(reverse('update_request_status', args=[own_req.id, 'approve']))
        own_req.refresh_from_db()
        self.assertEqual(own_req.status, 'Approved')

        cross = self.client.post(reverse('update_request_status', args=[other_req.id, 'approve']))
        self.assertEqual(cross.status_code, 404)
