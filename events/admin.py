from django.contrib import admin

from .models import Event, EventRegistration


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'club', 'date', 'time', 'venue', 'registration_enabled', 'max_seats')
    list_filter = ('club', 'date', 'registration_enabled')
    search_fields = ('title', 'venue')


@admin.register(EventRegistration)
class EventRegistrationAdmin(admin.ModelAdmin):
    list_display = ('event', 'student', 'phone', 'created_at')
    list_filter = ('event__club', 'event')
    search_fields = ('student__username', 'event__title', 'phone')
