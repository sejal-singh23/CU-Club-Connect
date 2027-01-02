from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from announcements.models import Announcement
from clubs.models import Club, ClubAdminProfile, JoinRequest


class SuperUserPortalTests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user(username='teststudent', password='password123')
        self.club = Club.objects.create(
            name='Coding Club',
            category='Tech',
            description='Coding.',
            coordinator='Dr. Smith',
            meeting_day='Wednesdays',
        )

    def test_superuser_auth_and_management(self):
        # Student cannot access superuser dashboard
        self.client.force_login(self.student)
        self.assertRedirects(self.client.get(reverse('superuser_dashboard')), reverse('clubs'))
        self.client.logout()

        # Non-superuser rejected on superuser login
        resp = self.client.post(
            reverse('superuser_login'), {'username': 'teststudent', 'password': 'password123'}
        )
        self.assertContains(resp, 'does not have super user access')

        # Register super user
        reg_resp = self.client.post(
            reverse('superuser_register'),
            {
                'first_name': 'Super',
                'username': 'campus_super',
                'email': 'super@cuclub.edu',
                'password': 'password123',
                'confirm_password': 'password123',
            },
        )
        self.assertRedirects(reg_resp, reverse('superuser_dashboard'))
        self.assertContains(self.client.get(reverse('superuser_dashboard')), 'Coding Club')

        # Create club from Assign Club page
        self.client.post(
            reverse('superuser_assign'),
            {
                'assign_type': 'create_club',
                'name': 'Chess Club',
                'category': 'Sports',
                'coordinator': 'Dr. Anand',
                'meeting_day': 'Fridays, 4 PM',
                'description': 'Tactics and tournaments.',
            },
        )
        chess = Club.objects.get(name='Chess Club')

        # Super user cannot assign student members directly
        self.client.post(
            reverse('superuser_assign'),
            {
                'assign_type': 'student_member',
                'user_id': str(self.student.id),
                'club_id': str(chess.id),
            },
        )
        self.assertFalse(JoinRequest.objects.filter(student=self.student, club=chess).exists())

        # Assign head of club (club admin)
        head = User.objects.create_user(username='chess_head', password='password123')
        self.client.post(
            reverse('superuser_assign'),
            {'assign_type': 'club_admin', 'user_id': str(head.id), 'club_id': str(chess.id)},
        )
        profile = ClubAdminProfile.objects.get(user=head, club=chess)

        # Post and delete announcement
        self.client.post(
            reverse('superuser_announcements'),
            {'club_id': str(chess.id), 'title': 'Chess Open', 'message': 'Friday rapid chess.'},
        )
        ann = Announcement.objects.get(title='Chess Open')
        self.client.post(reverse('superuser_delete_announcement', args=[ann.id]))
        self.assertFalse(Announcement.objects.filter(id=ann.id).exists())

        # Remove admin role, delete club, remove student
        self.client.post(reverse('superuser_remove_admin', args=[profile.id]))
        self.assertFalse(ClubAdminProfile.objects.filter(id=profile.id).exists())
        self.client.post(reverse('superuser_delete_club', args=[chess.id]))
        self.assertFalse(Club.objects.filter(id=chess.id).exists())
        self.client.post(reverse('superuser_delete_student', args=[head.id]))
        self.assertFalse(User.objects.filter(id=head.id).exists())
