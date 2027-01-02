from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from clubs.models import Club, ClubAdminProfile, JoinRequest

from .models import Notification


class NotificationsTests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user(username='student1', password='password123')
        self.other = User.objects.create_user(username='student2', password='password123')
        self.admin = User.objects.create_user(username='notif_admin', password='password123')
        self.club = Club.objects.create(
            name='Coding Club',
            category='Tech',
            description='Coding.',
            coordinator='Dr. Smith',
            meeting_day='Wednesdays',
        )
        ClubAdminProfile.objects.create(user=self.admin, club=self.club)
        JoinRequest.objects.create(student=self.student, club=self.club, status='Approved')

    def test_notifications_flow(self):
        self.client.force_login(self.admin)
        resp = self.client.post(
            reverse('club_admin_notifications'),
            {'target': 'approved_members', 'title': 'Team Sync', 'message': 'Starts at 4 PM.'},
        )
        self.assertRedirects(resp, reverse('club_admin_notifications'))
        self.assertEqual(Notification.objects.filter(recipient=self.student).count(), 1)
        self.assertEqual(Notification.objects.filter(recipient=self.other).count(), 0)

        self.client.post(
            reverse('club_admin_notifications'),
            {'target': 'all_students', 'title': 'Hackathon', 'message': 'Register now!'},
        )
        self.assertEqual(Notification.objects.filter(recipient=self.student).count(), 2)
        self.assertEqual(Notification.objects.filter(recipient=self.other).count(), 1)
        self.client.logout()

        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse('clubs')).context['unread_notifications_count'], 2)
        self.assertContains(self.client.get(reverse('notifications')), 'Team Sync')

        first = Notification.objects.get(recipient=self.student, title='Team Sync')
        self.client.post(reverse('mark_notification_read', args=[first.id]))
        first.refresh_from_db()
        self.assertTrue(first.is_read)

        self.client.post(reverse('mark_all_notifications_read'))
        self.assertEqual(
            Notification.objects.filter(recipient=self.student, is_read=False).count(), 0
        )
