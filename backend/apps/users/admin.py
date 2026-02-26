from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import Friendship, Profile, User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
	list_display = ("username", "email", "is_staff", "is_active")
	search_fields = ("username", "email")
	ordering = ("id",)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
	list_display = ("user", "display_name", "last_seen_at")
	search_fields = ("user__username", "display_name")


@admin.register(Friendship)
class FriendshipAdmin(admin.ModelAdmin):
	list_display = ("sender", "receiver", "status", "created_at")
	list_filter = ("status",)
	search_fields = ("sender__username", "receiver__username")
