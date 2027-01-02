import os
from datetime import date, time

import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cuclub.settings')
django.setup()

from django.contrib.auth.models import User  # noqa: E402

from announcements.models import Announcement  # noqa: E402
from clubs.models import Club, ClubAdminProfile, JoinRequest  # noqa: E402
from events.models import Event, EventRegistration  # noqa: E402
from notifications.models import Notification  # noqa: E402


def seed():
    # Demo student accounts
    for username, first_name, last_name in [
        ('student1', 'Aarav', 'Sharma'),
        ('student2', 'Priya', 'Verma'),
    ]:
        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                'first_name': first_name,
                'last_name': last_name,
                'email': f'{username}@cuclub.edu',
            },
        )
        if created:
            user.set_password('student123')
            user.save()

    # Sample clubs
    clubs_data = [
        {
            'name': 'CU Coding Club',
            'category': 'Tech',
            'description': 'Learn web development, competitive programming, and build real-world projects together.',
            'coordinator': 'Dr. Rohan Mehta',
            'meeting_day': 'Every Wednesday, 4:00 PM',
        },
        {
            'name': 'Robotics & AI Society',
            'category': 'Tech',
            'description': 'Hands-on workshops on Arduino, Raspberry Pi, machine learning, and campus robotics challenges.',
            'coordinator': 'Prof. Neha Kapoor',
            'meeting_day': 'Every Friday, 3:30 PM',
        },
        {
            'name': 'Bhangra & Cultural Crew',
            'category': 'Cultural',
            'description': 'Celebrate music, dance, and cultural festivals with performances across campus events.',
            'coordinator': 'Prof. Harpreet Singh',
            'meeting_day': 'Every Tuesday & Thursday, 5:00 PM',
        },
        {
            'name': 'Shutterbugs Photography',
            'category': 'Arts',
            'description': 'Explore portrait, street, and event photography with weekly photo walks and editing sessions.',
            'coordinator': 'Ms. Ananya Nair',
            'meeting_day': 'Every Saturday, 10:00 AM',
        },
        {
            'name': 'CU Athletics & Football',
            'category': 'Sports',
            'description': 'Regular practice matches, fitness training, and inter-college sports tournaments.',
            'coordinator': 'Coach Vikram Gill',
            'meeting_day': 'Monday to Friday, 6:30 AM',
        },
        {
            'name': 'Debate & Literary Club',
            'category': 'Academic',
            'description': 'Sharpen public speaking, critical thinking, and creative writing through debates and open mics.',
            'coordinator': 'Dr. Kavita Rao',
            'meeting_day': 'Every Thursday, 4:00 PM',
        },
    ]

    clubs = {}
    for data in clubs_data:
        club, _ = Club.objects.get_or_create(name=data['name'], defaults=data)
        clubs[club.name] = club

    # Sample events
    events_data = [
        {
            'title': 'Web Dev Starter Workshop',
            'club': clubs['CU Coding Club'],
            'date': date(2027, 1, 12),
            'time': time(14, 0),
            'venue': 'Block B1, Lab 302',
            'description': 'Build your first responsive portfolio using HTML, CSS, and JavaScript.',
        },
        {
            'title': 'Intro to Line-Follower Bots',
            'club': clubs['Robotics & AI Society'],
            'date': date(2027, 1, 16),
            'time': time(15, 0),
            'venue': 'Innovation Hub, Ground Floor',
            'description': 'Team up to assemble and test a basic sensor-guided robot.',
        },
        {
            'title': 'Winter Cultural Showcase',
            'club': clubs['Bhangra & Cultural Crew'],
            'date': date(2027, 1, 20),
            'time': time(17, 30),
            'venue': 'Main Auditorium',
            'description': 'An evening of folk dance, live music, and student performances.',
        },
        {
            'title': 'Campus Golden Hour Photowalk',
            'club': clubs['Shutterbugs Photography'],
            'date': date(2027, 1, 23),
            'time': time(16, 30),
            'venue': 'Central Courtyard',
            'description': 'Bring your camera or phone for a guided sunset photography session.',
        },
        {
            'title': 'Inter-Hostel Football Cup',
            'club': clubs['CU Athletics & Football'],
            'date': date(2027, 1, 28),
            'time': time(9, 0),
            'venue': 'University Sports Ground',
            'description': 'Knockout 7-a-side football tournament open to all student spectators.',
        },
        {
            'title': 'Open Mic & Parliamentary Debate',
            'club': clubs['Debate & Literary Club'],
            'date': date(2027, 2, 2),
            'time': time(15, 30),
            'venue': 'Block D2, Seminar Hall',
            'description': 'Debate trending tech topics followed by a short poetry open mic.',
        },
    ]

    for data in events_data:
        Event.objects.get_or_create(
            title=data['title'],
            club=data['club'],
            defaults={
                'date': data['date'],
                'time': data['time'],
                'venue': data['venue'],
                'description': data['description'],
            },
        )

    # Demo club admin account (CU Coding Club)
    admin_user, created = User.objects.get_or_create(
        username='admin_coding',
        defaults={
            'first_name': 'Rohan',
            'last_name': 'Mehta',
            'email': 'admin_coding@cuclub.edu',
        },
    )
    if created:
        admin_user.set_password('admin123')
        admin_user.save()

    ClubAdminProfile.objects.get_or_create(
        user=admin_user,
        defaults={'club': clubs['CU Coding Club']},
    )

    # Demo super user account
    super_user, created = User.objects.get_or_create(
        username='superadmin',
        defaults={
            'first_name': 'Campus',
            'last_name': 'SuperUser',
            'email': 'superadmin@cuclub.edu',
            'is_staff': True,
            'is_superuser': True,
        },
    )
    if created:
        super_user.set_password('super123')
        super_user.save()
    elif not super_user.is_superuser:
        super_user.is_superuser = True
        super_user.is_staff = True
        super_user.save()

    # Sample announcements
    announcements_data = [
        {
            'title': 'First Semester Orientation',
            'club': clubs['CU Coding Club'],
            'message': 'Welcome to all new and returning members! Our first meetup this Wednesday will cover project tracks and study groups.',
            'created_by': admin_user,
        },
        {
            'title': 'Bring Your Own Laptop',
            'club': clubs['Robotics & AI Society'],
            'message': 'For the upcoming line-follower bot session, please bring a laptop with the Arduino IDE installed.',
            'created_by': None,
        },
    ]

    for data in announcements_data:
        Announcement.objects.get_or_create(
            title=data['title'],
            club=data['club'],
            defaults={
                'message': data['message'],
                'created_by': data['created_by'],
            },
        )

    # Sample join request so the demo club admin sees one immediately
    student1 = User.objects.filter(username='student1').first()
    if student1:
        JoinRequest.objects.get_or_create(
            student=student1,
            club=clubs['CU Coding Club'],
        )

    # Enable registration on a sample event so students can try it right away
    workshop = Event.objects.filter(
        title='Web Dev Starter Workshop',
        club=clubs['CU Coding Club'],
    ).first()
    if workshop and not workshop.registration_enabled:
        workshop.registration_enabled = True
        workshop.registration_deadline = date(2027, 1, 10)
        workshop.max_seats = 40
        workshop.registration_instructions = 'Bring your laptop and college ID card. Please arrive 10 minutes early.'
        workshop.save()

    # Sample notification for student1
    if student1:
        Notification.objects.get_or_create(
            club=clubs['CU Coding Club'],
            recipient=student1,
            title='Welcome to CU Coding Club Updates',
            defaults={
                'message': 'Registration is now open for the Web Dev Starter Workshop. Reserve your seat on the Events page!',
                'created_by': admin_user,
            },
        )

    print(
        f'Seeded {User.objects.count()} users, {Club.objects.count()} clubs, '
        f'{Event.objects.count()} events, {ClubAdminProfile.objects.count()} club admins, '
        f'{Announcement.objects.count()} announcements, {Notification.objects.count()} notifications, '
        f'and {EventRegistration.objects.count()} event registrations.'
    )


if __name__ == '__main__':
    seed()
