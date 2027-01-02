from django.contrib import admin

from .models import Club, ClubAdminProfile, JoinRequest


@admin.register(Club)
class ClubAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'coordinator', 'meeting_day')
    list_filter = ('category',)
    search_fields = ('name', 'coordinator')


@admin.register(JoinRequest)
class JoinRequestAdmin(admin.ModelAdmin):
    list_display = ('student', 'club', 'status', 'created_at')
    list_filter = ('status', 'club')
    search_fields = ('student__username', 'club__name')


@admin.register(ClubAdminProfile)
class ClubAdminProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'club')
    list_filter = ('club',)
    search_fields = ('user__username', 'club__name')
