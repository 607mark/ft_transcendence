from django.conf import settings
from django.db import models
from django.db.models import F, Q


class Tournament(models.Model):
	PLAYER_COUNT_CHOICES = [
		(4, "4"),
		(8, "8"),
		(16, "16"),
		(32, "32"),
		(64, "64"),
	]
	STATUS_OPEN = "open"
	STATUS_IN_PROGRESS = "in_progress"
	STATUS_FINISHED = "finished"
	STATUS_CHOICES = [
		(STATUS_OPEN, "Open"),
		(STATUS_IN_PROGRESS, "In progress"),
		(STATUS_FINISHED, "Finished"),
	]
	START_MODE_MANUAL = "manual"
	START_MODE_AUTO = "auto"
	START_MODE_CHOICES = [
		(START_MODE_MANUAL, "Manual"),
		(START_MODE_AUTO, "Auto"),
	]
	SEED_MODE_JOIN_ORDER = "join_order"
	SEED_MODE_RANDOM = "random"
	SEED_MODE_CHOICES = [
		(SEED_MODE_JOIN_ORDER, "Join order"),
		(SEED_MODE_RANDOM, "Random"),
	]

	name = models.CharField(max_length=128)
	status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_OPEN)
	min_players = models.PositiveIntegerField(choices=PLAYER_COUNT_CHOICES, default=4)
	max_players = models.PositiveIntegerField(choices=PLAYER_COUNT_CHOICES, default=8)
	start_mode = models.CharField(max_length=16, choices=START_MODE_CHOICES, default=START_MODE_MANUAL)
	seed_mode = models.CharField(max_length=16, choices=SEED_MODE_CHOICES, default=SEED_MODE_JOIN_ORDER)
	winner_entry = models.ForeignKey(
		"tournaments.TournamentEntry",
		on_delete=models.SET_NULL,
		related_name="won_tournaments",
		null=True,
		blank=True,
	)
	created_at = models.DateTimeField(auto_now_add=True)
	started_at = models.DateTimeField(null=True, blank=True)
	ended_at = models.DateTimeField(null=True, blank=True)

	class Meta:
		db_table = "tournaments"
		constraints = [
			models.CheckConstraint(
				check=Q(min_players__in=[4, 8, 16, 32, 64]),
				name="tournament_min_players_allowed",
			),
			models.CheckConstraint(
				check=Q(max_players__in=[4, 8, 16, 32, 64]),
				name="tournament_max_players_allowed",
			),
			models.CheckConstraint(
				check=Q(min_players__lte=F("max_players")),
				name="tournament_min_players_lte_max_players",
			),
		]

	def __str__(self) -> str:
		return f"Tournament({self.id}, {self.name})"


class TournamentEntry(models.Model):
	STATUS_QUEUED = "queued"
	STATUS_ASSIGNED = "assigned"
	STATUS_ELIMINATED = "eliminated"
	STATUS_WON = "won"
	STATUS_CHOICES = [
		(STATUS_QUEUED, "Queued"),
		(STATUS_ASSIGNED, "Assigned"),
		(STATUS_ELIMINATED, "Eliminated"),
		(STATUS_WON, "Won"),
	]

	tournament = models.ForeignKey(
		"tournaments.Tournament",
		on_delete=models.CASCADE,
		related_name="entries",
	)
	user = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		on_delete=models.CASCADE,
		related_name="tournament_entries",
	)
	seed = models.PositiveIntegerField(null=True, blank=True)
	status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_QUEUED)
	match = models.ForeignKey(
		"game.Match",
		on_delete=models.SET_NULL,
		related_name="tournament_entries",
		null=True,
		blank=True,
	)
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		db_table = "tournament_entries"
		constraints = [
			models.UniqueConstraint(
				fields=["tournament", "user"],
				name="uniq_tournament_entry_user",
			),
			models.UniqueConstraint(
				fields=["tournament", "seed"],
				condition=Q(seed__isnull=False),
				name="uniq_tournament_entry_seed",
			),
		]

	def __str__(self) -> str:
		return f"TournamentEntry(tournament={self.tournament_id}, user={self.user_id})"
