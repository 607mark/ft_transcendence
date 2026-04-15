from django.contrib import admin

from .models import GameSettings, Match, MatchParticipant, UserStats


@admin.register(GameSettings)
class GameSettingsAdmin(admin.ModelAdmin):
	list_display = ("id", "owner_user", "created_at")
	search_fields = ("owner_user__username", "owner_user__email")


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
	list_display = (
		"id",
		"status",
		"tournament",
		"tournament_round",
		"started_at",
		"ended_at",
		"winner_participant",
	)
	list_filter = ("status",)
	search_fields = ("id__exact", "tournament__id__exact")


@admin.register(MatchParticipant)
class MatchParticipantAdmin(admin.ModelAdmin):
	list_display = ("id", "match", "user", "team", "score", "result")
	list_filter = ("result", "team")
	search_fields = ("match__id__exact", "user__username", "user__email")


@admin.register(UserStats)
class UserStatsAdmin(admin.ModelAdmin):
	list_display = ("id", "user", "wins", "losses", "rank", "level", "last_match_at")
	search_fields = ("user__username", "user__email")
