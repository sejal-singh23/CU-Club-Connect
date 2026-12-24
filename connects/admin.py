from django.contrib import admin

from .models import Club, Event, JoinRequest


@admin.register(Club)
class ClubAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'coordinator', 'meeting_day')
    list_filter = ('category',)
    search_fields = ('name', 'coordinator')


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'club', 'date', 'time', 'venue')
    list_filter = ('club', 'date')
    search_fields = ('title', 'venue')


@admin.register(JoinRequest)
class JoinRequestAdmin(admin.ModelAdmin):
    list_display = ('student', 'club', 'status', 'created_at')
    list_filter = ('status', 'club')
    search_fields = ('student__username', 'club__name')
