from __future__ import annotations

import copy
import re

from django.db import transaction
from django.utils import timezone

from .models import Match, MatchParticipant, UserStats

DEFAULT_GAME_SETTINGS = {
	"ball_speed": 300,
	"paddle_speed": 400,
	"background_color": "#0a0a0f",
	"center_line_color": "#1a1a2e",
	"paddle_color": "#e0e0f0",
	"ball_color": "#ffffff",
}

GAME_SETTINGS_BOUNDS = {
	"ball_speed": (150, 600),
	"paddle_speed": (200, 800),
}

HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


def default_game_settings() -> dict[str, object]:
	return copy.deepcopy(DEFAULT_GAME_SETTINGS)


def _merge_game_settings(settings_json: dict[str, object] | None) -> dict[str, object]:
	settings = default_game_settings()
	if isinstance(settings_json, dict):
		for key in DEFAULT_GAME_SETTINGS:
			if key in settings_json:
				settings[key] = _sanitize_game_setting_value(key, settings_json[key], settings[key])
	return settings


def _sanitize_game_setting_value(key: str, value: object, fallback: object) -> object:
	if key in GAME_SETTINGS_BOUNDS:
		min_value, max_value = GAME_SETTINGS_BOUNDS[key]
		try:
			int_value = int(value)
		except (TypeError, ValueError):
			return fallback
		if min_value <= int_value <= max_value:
			return int_value
		return fallback

	if isinstance(fallback, str):
		if isinstance(value, str) and HEX_COLOR_RE.match(value):
			return value
		return fallback

	return fallback


def get_user_game_settings(user) -> dict[str, object]:
	settings_record = user.game_settings.order_by("-created_at", "-id").first()
	return _merge_game_settings(settings_record.settings_json if settings_record is not None else None)


def save_user_game_settings(user, updates: dict[str, object]) -> dict[str, object]:
	with transaction.atomic():
		user.__class__.objects.select_for_update().get(pk=user.pk)
		settings_record = user.game_settings.select_for_update().order_by("-created_at", "-id").first()
		settings = _merge_game_settings(settings_record.settings_json if settings_record is not None else None)
		settings.update(updates)

		if settings_record is None:
			user.game_settings.create(settings_json=settings)
		else:
			settings_record.settings_json = settings
			settings_record.save(update_fields=["settings_json"])

		return settings


USER_STATS_AGGREGATE_FIELDS = [
	"wins",
	"losses",
	"last_match_at",
	"online_wins",
	"online_losses",
	"online_last_match_at",
	"tournament_wins",
	"tournament_losses",
	"tournament_last_match_at",
]


def _reset_stats_aggregates(stats: UserStats) -> None:
	stats.wins = 0
	stats.losses = 0
	stats.last_match_at = None
	stats.online_wins = 0
	stats.online_losses = 0
	stats.online_last_match_at = None
	stats.tournament_wins = 0
	stats.tournament_losses = 0
	stats.tournament_last_match_at = None


def _apply_match_result_to_stats(
	stats: UserStats,
	result: str | None,
	ended_at,
	*,
	is_tournament_match: bool,
) -> None:
	if ended_at is not None:
		stats.last_match_at = ended_at

	if result == MatchParticipant.RESULT_WIN:
		stats.wins += 1
	elif result == MatchParticipant.RESULT_LOSS:
		stats.losses += 1

	if is_tournament_match:
		if ended_at is not None:
			stats.tournament_last_match_at = ended_at
		if result == MatchParticipant.RESULT_WIN:
			stats.tournament_wins += 1
		elif result == MatchParticipant.RESULT_LOSS:
			stats.tournament_losses += 1
	else:
		if ended_at is not None:
			stats.online_last_match_at = ended_at
		if result == MatchParticipant.RESULT_WIN:
			stats.online_wins += 1
		elif result == MatchParticipant.RESULT_LOSS:
			stats.online_losses += 1


def rebuild_user_stats_from_matches() -> None:
	with transaction.atomic():
		stats_by_user_id = {
			stats.user_id: stats
			for stats in UserStats.objects.select_for_update().select_related("user")
		}
		for stats in stats_by_user_id.values():
			_reset_stats_aggregates(stats)

		participant_rows = (
			MatchParticipant.objects.select_related("match", "user")
			.filter(match__status=Match.STATUS_FINISHED, match__ended_at__isnull=False)
			.exclude(result__isnull=True)
			.order_by("match__ended_at", "match_id", "id")
		)

		for participant in participant_rows:
			stats = stats_by_user_id.get(participant.user_id)
			if stats is None:
				stats = UserStats.objects.create(user=participant.user)
				stats_by_user_id[participant.user_id] = stats
			_apply_match_result_to_stats(
				stats,
				participant.result,
				participant.match.ended_at,
				is_tournament_match=participant.match.tournament_id is not None,
			)

		for stats in stats_by_user_id.values():
			stats.save(update_fields=USER_STATS_AGGREGATE_FIELDS)


def create_active_match(player_slots: list[tuple[int, int]]) -> int:
	if len(player_slots) != 2:
		raise ValueError("Exactly two player slots are required.")
	player_numbers = [player_number for player_number, _ in player_slots]
	user_ids = [user_id for _, user_id in player_slots]
	if set(player_numbers) != {1, 2}:
		raise ValueError("Player slots must use player numbers 1 and 2 exactly once.")
	if len(set(user_ids)) != 2:
		raise ValueError("Player slots must contain two distinct users.")

	with transaction.atomic():
		match = Match.objects.create(
			status=Match.STATUS_ACTIVE,
			started_at=timezone.now(),
		)

		MatchParticipant.objects.bulk_create(
			[
				MatchParticipant(
					match=match,
					user_id=user_id,
					team=player_number,
				)
				for player_number, user_id in sorted(player_slots, key=lambda item: item[0])
			]
		)

		return match.id


def activate_existing_match(match_id: int, player_slots: list[tuple[int, int]]) -> int:
	if len(player_slots) != 2:
		raise ValueError("Exactly two player slots are required.")
	player_numbers = [player_number for player_number, _ in player_slots]
	user_ids = [user_id for _, user_id in player_slots]
	if set(player_numbers) != {1, 2}:
		raise ValueError("Player slots must use player numbers 1 and 2 exactly once.")
	if len(set(user_ids)) != 2:
		raise ValueError("Player slots must contain two distinct users.")

	with transaction.atomic():
		match = Match.objects.select_for_update().get(id=match_id)
		if match.status == Match.STATUS_FINISHED or match.ended_at is not None:
			raise ValueError("Match is already finished.")
		if match.status == Match.STATUS_CANCELED:
			raise ValueError("Match is canceled.")

		participant_rows = list(
			MatchParticipant.objects.select_for_update()
			.filter(match=match)
			.order_by("team", "id")
		)
		if len(participant_rows) != 2 or {participant.team for participant in participant_rows} != {1, 2}:
			raise ValueError("Match must have exactly two assigned participants with teams 1 and 2.")

		expected_slots = {player_number: user_id for player_number, user_id in player_slots}
		actual_slots = {participant.team: participant.user_id for participant in participant_rows}
		if actual_slots != expected_slots:
			raise ValueError("Match participants do not match the assigned room players.")

		update_fields: list[str] = []
		if match.status != Match.STATUS_ACTIVE:
			match.status = Match.STATUS_ACTIVE
			update_fields.append("status")
		if match.started_at is None:
			match.started_at = timezone.now()
			update_fields.append("started_at")
		if update_fields:
			match.save(update_fields=update_fields)

		return match.id


def finalize_match_result(match_id: int, final_score: list[int], winner_player_number: int) -> None:
	if len(final_score) != 2:
		raise ValueError("Final score must contain exactly two entries.")
	if winner_player_number not in (1, 2):
		raise ValueError("Winner player number must be 1 or 2.")

	from apps.tournaments.services import advance_tournament_after_match

	with transaction.atomic():
		match = Match.objects.select_for_update().get(id=match_id)
		if match.status == Match.STATUS_FINISHED or match.ended_at is not None:
			return
		is_tournament_match = match.tournament_id is not None

		participant_rows = list(
			MatchParticipant.objects.select_for_update()
			.select_related("user")
			.filter(match=match)
		)
		if len(participant_rows) != 2 or {participant.team for participant in participant_rows} != {1, 2}:
			raise ValueError("Match must have exactly two participants with teams 1 and 2.")
		participants = {participant.team: participant for participant in participant_rows}

		ended_at = timezone.now()
		winner_participant = participants[winner_player_number]

		for player_number, participant in participants.items():
			participant.score = final_score[player_number - 1]
			participant.result = (
				MatchParticipant.RESULT_WIN
				if player_number == winner_player_number
				else MatchParticipant.RESULT_LOSS
			)
			participant.save(update_fields=["score", "result"])

			stats, _ = UserStats.objects.select_for_update().get_or_create(user=participant.user)
			_apply_match_result_to_stats(
				stats,
				participant.result,
				ended_at,
				is_tournament_match=is_tournament_match,
			)
			stats.save(update_fields=USER_STATS_AGGREGATE_FIELDS)

		match.status = Match.STATUS_FINISHED
		match.ended_at = ended_at
		match.winner_participant = winner_participant
		match.save(update_fields=["status", "ended_at", "winner_participant"])

		if match.tournament_id is not None:
			advance_tournament_after_match(match.id)
