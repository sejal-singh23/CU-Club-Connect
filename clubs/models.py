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
        db_table = 'connects_club'
        ordering = ['name']

    def __str__(self):
        return self.name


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
        db_table = 'connects_joinrequest'
        unique_together = ('student', 'club')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.student.username} -> {self.club.name} ({self.status})'


class ClubAdminProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='club_admin_profile')
    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name='admins')

    class Meta:
        db_table = 'connects_clubadminprofile'

    def __str__(self):
        return f'{self.user.username} (Admin of {self.club.name})'
