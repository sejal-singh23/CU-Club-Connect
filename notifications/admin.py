from django.contrib import admin

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'club', 'recipient', 'is_read', 'created_at')
    list_filter = ('club', 'is_read')
    search_fields = ('title', 'message', 'recipient__username')
