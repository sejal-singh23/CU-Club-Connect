from django.contrib.auth.models import User
from django.db import models


class Club(models.Model):
    CATEGORY_CHOICES = [
        ('Tech', 'Tech'),
        ('Cultural', 'Cultural'),
        ('Sports', 'Sports'),
        ('Arts', 'Arts'),
        ('Academic', 'Academic'),
    ]

    name = models.CharField(max_length=100, unique=True)
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES)
    description = models.TextField()
    coordinator = models.CharField(max_length=100)
    meeting_day = models.CharField(max_length=50)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Event(models.Model):
    title = models.CharField(max_length=120)
    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name='events')
    date = models.DateField()
    time = models.TimeField()
    venue = models.CharField(max_length=120)
    description = models.TextField()
    registration_enabled = models.BooleanField(default=False)
    registration_deadline = models.DateField(null=True, blank=True)
    max_seats = models.PositiveIntegerField(null=True, blank=True)
    registration_instructions = models.TextField(blank=True)

    class Meta:
        ordering = ['date', 'time']

    def __str__(self):
        return f'{self.title} ({self.club.name})'


class JoinRequest(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='join_requests')
    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name='join_requests')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'club')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.student.username} -> {self.club.name} ({self.status})'


class ClubAdminProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='club_admin_profile')
    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name='admins')

    def __str__(self):
        return f'{self.user.username} (Admin of {self.club.name})'


class Announcement(models.Model):
    title = models.CharField(max_length=150)
    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name='announcements')
    message = models.TextField()
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='announcements',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} ({self.club.name})'


class Notification(models.Model):
    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name='notifications')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=150)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sent_notifications',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} -> {self.recipient.username} ({self.club.name})'


class EventRegistration(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='registrations')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='event_registrations')
    phone = models.CharField(max_length=20, blank=True)
    notes = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('event', 'student')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.student.username} -> {self.event.title}'
