from django.contrib import admin

from .models import ChatMessage, ChatParticipant, ChatThread


@admin.register(ChatThread)
class ChatThreadAdmin(admin.ModelAdmin):
	list_display = ("id", "type", "created_at")
	list_filter = ("type",)


@admin.register(ChatParticipant)
class ChatParticipantAdmin(admin.ModelAdmin):
	list_display = ("thread", "user")
	search_fields = ("user__username",)


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
	list_display = ("thread", "sender", "created_at")
	search_fields = ("sender__username", "content")
