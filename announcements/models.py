from django.contrib.auth.models import User
from django.db import models

from clubs.models import Club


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
        db_table = 'connects_announcement'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} ({self.club.name})'
