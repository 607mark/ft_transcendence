from django.contrib import admin

from .models import Tournament, TournamentEntry


@admin.register(Tournament)
class TournamentAdmin(admin.ModelAdmin):
	list_display = (
		"id",
		"name",
		"status",
		"min_players",
		"max_players",
		"start_mode",
		"seed_mode",
		"winner_entry",
		"created_at",
		"started_at",
		"ended_at",
	)
	list_filter = ("status", "start_mode", "seed_mode")
	search_fields = ("id__exact", "name")


@admin.register(TournamentEntry)
class TournamentEntryAdmin(admin.ModelAdmin):
	list_display = ("id", "tournament", "user", "seed", "status", "match", "created_at")
	list_filter = ("status",)
	search_fields = ("tournament__id__exact", "tournament__name", "user__username", "user__email")
