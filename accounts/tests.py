import tempfile

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from clubs.models import Club, ClubAdminProfile, JoinRequest

from .models import UserProfile


class AccountsTests(TestCase):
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

    def test_invalid_login_shows_error(self):
        response = self.client.post(
            reverse('login'), {'username': 'teststudent', 'password': 'wrong'}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid username or password')

    def test_student_registration_flow(self):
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

    def test_student_and_club_admin_profile_pages(self):
        self.assertRedirects(
            self.client.get(reverse('profile')),
            f"{reverse('login')}?next={reverse('profile')}",
        )

        JoinRequest.objects.create(student=self.user, club=self.club, status='Approved')
        self.client.force_login(self.user)
        student_profile = self.client.get(reverse('profile'))
        self.assertEqual(student_profile.status_code, 200)
        self.assertContains(student_profile, 'Student')
        self.assertContains(student_profile, '@teststudent')
        self.assertContains(student_profile, 'Coding Club')
        self.assertContains(student_profile, 'Approved')
        self.client.logout()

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

    def test_profile_edit_photo_and_bottom_logout(self):
        png_bytes = (
            b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
            b'\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\nIDATx\x9cc\x00\x01\x00'
            b'\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82'
        )
        with tempfile.TemporaryDirectory() as media_dir:
            with override_settings(MEDIA_ROOT=media_dir):
                self.client.force_login(self.user)

                clubs_page = self.client.get(reverse('clubs'))
                self.assertNotContains(clubs_page, 'Log Out')

                profile_page = self.client.get(reverse('profile'))
                self.assertContains(profile_page, 'Log Out')
                html = profile_page.content.decode()
                self.assertGreater(html.rfind('Log Out'), html.rfind('My Registered Events'))

                bad_file = SimpleUploadedFile('notes.txt', b'not an image', content_type='text/plain')
                bad_resp = self.client.post(
                    reverse('edit_profile'), {'first_name': 'Test', 'photo': bad_file}
                )
                self.assertContains(bad_resp, 'JPG, PNG, GIF, or WEBP')

                valid_png = SimpleUploadedFile('avatar.png', png_bytes, content_type='image/png')
                edit_resp = self.client.post(
                    reverse('edit_profile'),
                    {
                        'first_name': 'Aarav',
                        'last_name': 'Patel',
                        'email': 'aarav@cuclub.edu',
                        'phone': '9876543210',
                        'department': 'CSE',
                        'year_or_designation': '3rd Year',
                        'bio': 'Love coding.',
                        'photo': valid_png,
                    },
                )
                self.assertRedirects(edit_resp, reverse('profile'))

                profile = UserProfile.objects.get(user=self.user)
                self.assertTrue(bool(profile.photo))
                self.assertContains(self.client.get(reverse('profile')), profile.photo.url)

                self.client.post(reverse('remove_profile_photo'))
                profile.refresh_from_db()
                self.assertFalse(bool(profile.photo))
