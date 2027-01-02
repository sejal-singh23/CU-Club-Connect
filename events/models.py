from django.contrib.auth.models import User
from django.db import models

from clubs.models import Club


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
        db_table = 'connects_event'
        ordering = ['date', 'time']

    def __str__(self):
        return f'{self.title} ({self.club.name})'


class EventRegistration(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='registrations')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='event_registrations')
    phone = models.CharField(max_length=20, blank=True)
    notes = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'connects_eventregistration'
        unique_together = ('event', 'student')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.student.username} -> {self.event.title}'
