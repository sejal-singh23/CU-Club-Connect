from django.contrib.auth.models import User
from django.db import models

from clubs.models import Club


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
        db_table = 'connects_notification'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} -> {self.recipient.username} ({self.club.name})'
