from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from clubs.models import Club, ClubAdminProfile

from .models import Announcement


class AnnouncementsTests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user(username='student1', password='password123')
        self.admin = User.objects.create_user(username='ann_admin', password='password123')
        self.club = Club.objects.create(
            name='Coding Club',
            category='Tech',
            description='Coding.',
            coordinator='Dr. Smith',
            meeting_day='Wednesdays',
        )
        ClubAdminProfile.objects.create(user=self.admin, club=self.club)

    def test_post_and_view_announcement(self):
        self.client.force_login(self.admin)
        resp = self.client.post(
            reverse('club_admin_announcements'),
            {'title': 'Session Moved', 'message': 'Now in Lab 102.'},
        )
        self.assertRedirects(resp, reverse('club_admin_announcements'))
        self.assertTrue(Announcement.objects.filter(title='Session Moved', club=self.club).exists())
        self.client.logout()

        self.client.force_login(self.student)
        page = self.client.get(reverse('announcements'))
        self.assertContains(page, 'Session Moved')
        self.assertContains(page, 'Now in Lab 102.')
