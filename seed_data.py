import os
from datetime import date, time

import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cuclub.settings')
django.setup()

from django.contrib.auth.models import User  # noqa: E402

from connects.models import Club, Event  # noqa: E402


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

    print(f'Seeded {User.objects.count()} users, {Club.objects.count()} clubs, and {Event.objects.count()} events.')


if __name__ == '__main__':
    seed()
