
from django.contrib import admin
from .models import Group, GroupMembership


@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(GroupMembership)
class GroupMembershipAdmin(admin.ModelAdmin):
    list_display = ("student", "group", "joined_at", "is_active")
    list_filter = ("group", "is_active")
    search_fields = ("student__username", "group__name")
    readonly_fields = ("joined_at",)
