from django.conf import settings
from django.db import models
from django.db.models import Q


class GameSettings(models.Model):
	owner_user = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		on_delete=models.SET_NULL,
		related_name="game_settings",
		null=True,
		blank=True,
	)
	settings_json = models.JSONField(default=dict)
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		db_table = "game_settings"
		verbose_name_plural = "game settings"

	def __str__(self) -> str:
		return f"GameSettings({self.id})"


class Match(models.Model):
	STATUS_SCHEDULED = "scheduled"
	STATUS_ACTIVE = "active"
	STATUS_FINISHED = "finished"
	STATUS_CANCELED = "canceled"
	STATUS_CHOICES = [
		(STATUS_SCHEDULED, "Scheduled"),
		(STATUS_ACTIVE, "Active"),
		(STATUS_FINISHED, "Finished"),
		(STATUS_CANCELED, "Canceled"),
	]

	status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_SCHEDULED)
	tournament = models.ForeignKey(
		"tournaments.Tournament",
		on_delete=models.PROTECT,
		related_name="matches",
		null=True,
		blank=True,
	)
	tournament_round = models.PositiveIntegerField(null=True, blank=True)
	started_at = models.DateTimeField(null=True, blank=True)
	ended_at = models.DateTimeField(null=True, blank=True)
	settings = models.ForeignKey(
		"game.GameSettings",
		on_delete=models.SET_NULL,
		related_name="matches",
		null=True,
		blank=True,
	)
	winner_participant = models.ForeignKey(
		"game.MatchParticipant",
		on_delete=models.SET_NULL,
		related_name="won_matches",
		null=True,
		blank=True,
	)

	class Meta:
		db_table = "matches"
		verbose_name_plural = "matches"
		constraints = [
			models.CheckConstraint(
				check=(
					Q(tournament__isnull=True, tournament_round__isnull=True)
					| Q(tournament__isnull=False, tournament_round__isnull=False)
				),
				name="match_tournament_round_pairing",
			),
		]

	def __str__(self) -> str:
		return f"Match({self.id}, {self.status})"


class MatchParticipant(models.Model):
	RESULT_WIN = "win"
	RESULT_LOSS = "loss"
	RESULT_DRAW = "draw"
	RESULT_CHOICES = [
		(RESULT_WIN, "Win"),
		(RESULT_LOSS, "Loss"),
		(RESULT_DRAW, "Draw"),
	]

	match = models.ForeignKey(
		"game.Match",
		on_delete=models.CASCADE,
		related_name="participants",
	)
	user = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		on_delete=models.CASCADE,
		related_name="match_participations",
	)
	team = models.PositiveSmallIntegerField(null=True, blank=True)
	score = models.PositiveIntegerField(default=0)
	result = models.CharField(max_length=8, choices=RESULT_CHOICES, null=True, blank=True)

	class Meta:
		db_table = "match_participants"
		constraints = [
			models.UniqueConstraint(
				fields=["match", "user"],
				name="uniq_match_participant",
			),
		]

	def __str__(self) -> str:
		return f"MatchParticipant(match={self.match_id}, user={self.user_id})"


class UserStats(models.Model):
	user = models.OneToOneField(
		settings.AUTH_USER_MODEL,
		on_delete=models.CASCADE,
		related_name="stats",
	)
	wins = models.PositiveIntegerField(default=0)
	losses = models.PositiveIntegerField(default=0)
	online_wins = models.PositiveIntegerField(default=0)
	online_losses = models.PositiveIntegerField(default=0)
	tournament_wins = models.PositiveIntegerField(default=0)
	tournament_losses = models.PositiveIntegerField(default=0)
	rank = models.PositiveIntegerField(null=True, blank=True)
	level = models.PositiveIntegerField(null=True, blank=True)
	last_match_at = models.DateTimeField(null=True, blank=True)
	online_last_match_at = models.DateTimeField(null=True, blank=True)
	tournament_last_match_at = models.DateTimeField(null=True, blank=True)

	class Meta:
		db_table = "user_stats"
		verbose_name_plural = "user stats"

	def __str__(self) -> str:
		return f"UserStats({self.user_id})"
