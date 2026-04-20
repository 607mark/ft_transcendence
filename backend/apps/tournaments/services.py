import math
import random

from django.db import transaction
from django.utils import timezone

from apps.game.registry import RoomRegistryEntry, create_tournament_match_room_entry
from apps.game.models import Match, MatchParticipant
from apps.game.services import default_game_settings
from apps.tournaments.models import ALLOWED_PLAYER_COUNTS, Tournament, TournamentEntry


ENTRY_STATUS_TRANSITIONS: dict[str, set[str]] = {
	TournamentEntry.STATUS_QUEUED: {TournamentEntry.STATUS_ASSIGNED},
	TournamentEntry.STATUS_ASSIGNED: {
		TournamentEntry.STATUS_ELIMINATED,
		TournamentEntry.STATUS_WON,
	},
	TournamentEntry.STATUS_ELIMINATED: set(),
	TournamentEntry.STATUS_WON: set(),
}


def can_transition_entry_status(current_status: str, target_status: str) -> bool:
	return target_status in ENTRY_STATUS_TRANSITIONS.get(current_status, set())


def transition_entry_status(entry: TournamentEntry, target_status: str) -> TournamentEntry:
	if entry.status == target_status:
		return entry

	if not can_transition_entry_status(entry.status, target_status):
		raise ValueError(
			f"Invalid tournament entry status transition: {entry.status} -> {target_status}"
		)

	entry.status = target_status
	entry.save(update_fields=["status"])
	return entry


def registration_count_can_start(count: int, min_players: int, max_players: int) -> bool:
	return count in ALLOWED_PLAYER_COUNTS and min_players <= count <= max_players


def _assign_seeds(entries: list[TournamentEntry], seed_mode: str) -> None:
	if seed_mode == Tournament.SEED_MODE_JOIN_ORDER:
		ordered = sorted(entries, key=lambda entry: (entry.created_at, entry.id))
	else:
		ordered = list(entries)
		random.SystemRandom().shuffle(ordered)

	for seed, entry in enumerate(ordered, start=1):
		entry.seed = seed

	TournamentEntry.objects.bulk_update(ordered, ["seed"])


def _first_round_pairs(entries: list[TournamentEntry]) -> list[tuple[TournamentEntry, TournamentEntry]]:
	ordered = sorted(entries, key=lambda entry: entry.seed or 0)
	count = len(ordered)
	return [
		(ordered[index], ordered[count - 1 - index])
		for index in range(count // 2)
	]


def generate_tournament_bracket(tournament_id: int) -> Tournament:
	with transaction.atomic():
		tournament = Tournament.objects.select_for_update().get(id=tournament_id)
		if tournament.status != Tournament.STATUS_OPEN:
			raise ValueError("Tournament is not open for bracket generation.")

		entries = list(
			TournamentEntry.objects.select_for_update()
			.select_related("user")
			.filter(tournament=tournament)
			.order_by("created_at", "id")
		)
		entry_count = len(entries)
		if entry_count < tournament.min_players:
			raise ValueError("Tournament does not have enough registered players to start.")
		if entry_count > tournament.max_players:
			raise ValueError("Tournament has more registered players than the configured maximum.")
		if entry_count not in ALLOWED_PLAYER_COUNTS:
			raise ValueError("Registered player count must be a supported bracket size.")

		_assign_seeds(entries, tournament.seed_mode)

		total_rounds = int(math.log2(entry_count))
		matches_by_round: dict[int, list[Match]] = {}
		for round_number in range(1, total_rounds + 1):
			round_matches = []
			for _ in range(entry_count // (2**round_number)):
				round_matches.append(
					Match.objects.create(
						status=Match.STATUS_SCHEDULED,
						tournament=tournament,
						tournament_round=round_number,
					)
				)
			matches_by_round[round_number] = round_matches

		round_one_pairs = _first_round_pairs(entries)
		match_participants: list[MatchParticipant] = []
		updated_entries: list[TournamentEntry] = []
		for match, (left_entry, right_entry) in zip(matches_by_round[1], round_one_pairs, strict=True):
			match_participants.extend(
				[
					MatchParticipant(match=match, user=left_entry.user, team=1),
					MatchParticipant(match=match, user=right_entry.user, team=2),
				]
			)
			left_entry.match = match
			left_entry.status = TournamentEntry.STATUS_ASSIGNED
			right_entry.match = match
			right_entry.status = TournamentEntry.STATUS_ASSIGNED
			updated_entries.extend([left_entry, right_entry])

		MatchParticipant.objects.bulk_create(match_participants)
		TournamentEntry.objects.bulk_update(updated_entries, ["match", "status"])

		tournament.status = Tournament.STATUS_IN_PROGRESS
		tournament.started_at = timezone.now()
		tournament.winner_entry = None
		tournament.save(update_fields=["status", "started_at", "winner_entry"])
		return tournament


def create_or_reuse_tournament_match_room(match_id: int, requester_user_id: int) -> tuple[RoomRegistryEntry, bool]:
	with transaction.atomic():
		match = Match.objects.select_for_update().get(id=match_id)
		if match.tournament_id is None:
			raise ValueError("Match is not part of a tournament.")
		if match.status == Match.STATUS_FINISHED or match.ended_at is not None:
			raise ValueError("Tournament match is already finished.")
		if match.status == Match.STATUS_CANCELED:
			raise ValueError("Tournament match is not available.")

		participant_rows = list(
			MatchParticipant.objects.select_for_update()
			.filter(match=match)
			.order_by("team", "id")
		)
		if len(participant_rows) != 2 or {participant.team for participant in participant_rows} != {1, 2}:
			raise ValueError("Tournament match is not ready for play.")

		player_slots = {participant.user_id: participant.team for participant in participant_rows}
		if requester_user_id not in player_slots:
			raise PermissionError("You are not assigned to this tournament match.")

		assigned_entry_count = (
			TournamentEntry.objects.select_for_update()
			.filter(
				tournament_id=match.tournament_id,
				match=match,
				status=TournamentEntry.STATUS_ASSIGNED,
				user_id__in=player_slots.keys(),
			)
			.count()
		)
		if assigned_entry_count != 2:
			raise ValueError("Tournament match is not ready for play.")

	entry, created = create_tournament_match_room_entry(
		match.id,
		requester_user_id,
		player_slots,
		default_game_settings(),
	)
	return entry, created


def advance_tournament_after_match(match_id: int) -> Tournament | None:
	with transaction.atomic():
		match = Match.objects.select_for_update().get(id=match_id)
		if match.tournament_id is None or match.tournament_round is None or match.winner_participant_id is None:
			return None

		tournament = Tournament.objects.select_for_update().get(id=match.tournament_id)
		participant_rows = list(
			MatchParticipant.objects.select_for_update()
			.select_related("user")
			.filter(match=match)
		)
		if len(participant_rows) != 2 or {participant.team for participant in participant_rows} != {1, 2}:
			raise ValueError("Tournament match must have exactly two participants with teams 1 and 2.")
		participants = {participant.team: participant for participant in participant_rows}

		winner_participant = next(
			(participant for participant in participant_rows if participant.id == match.winner_participant_id),
			None,
		)
		if winner_participant is None:
			raise ValueError("Tournament winner participant was not found among match participants.")
		loser_player_number = 1 if winner_participant.team == 2 else 2
		loser_participant = participants[loser_player_number]

		entries = {
			entry.user_id: entry
			for entry in TournamentEntry.objects.select_for_update().filter(
				tournament=tournament,
				user_id__in=[winner_participant.user_id, loser_participant.user_id],
			)
		}
		if set(entries) != {winner_participant.user_id, loser_participant.user_id}:
			raise ValueError("Tournament entries for finished match participants were not found.")

		winner_entry = entries[winner_participant.user_id]
		loser_entry = entries[loser_participant.user_id]
		transition_entry_status(loser_entry, TournamentEntry.STATUS_ELIMINATED)

		next_round_matches = list(
			Match.objects.select_for_update()
			.filter(tournament=tournament, tournament_round=match.tournament_round + 1)
			.order_by("id")
		)
		if not next_round_matches:
			transition_entry_status(winner_entry, TournamentEntry.STATUS_WON)
			tournament.status = Tournament.STATUS_FINISHED
			tournament.ended_at = match.ended_at or timezone.now()
			tournament.winner_entry = winner_entry
			tournament.save(update_fields=["status", "ended_at", "winner_entry"])
			return tournament

		current_round_match_ids = list(
			Match.objects.select_for_update()
			.filter(tournament=tournament, tournament_round=match.tournament_round)
			.order_by("id")
			.values_list("id", flat=True)
		)
		try:
			current_match_index = current_round_match_ids.index(match.id)
		except ValueError as exc:
			raise ValueError("Finished match was not found in its tournament round.") from exc

		next_match = next_round_matches[current_match_index // 2]
		next_team = 1 if current_match_index % 2 == 0 else 2
		if (
			MatchParticipant.objects.select_for_update()
			.filter(match=next_match, team=next_team)
			.exclude(user=winner_entry.user)
			.exists()
		):
			raise ValueError("Next-round team slot is already occupied by a different participant.")

		MatchParticipant.objects.update_or_create(
			match=next_match,
			user=winner_entry.user,
			defaults={"team": next_team},
		)
		winner_entry.match = next_match
		winner_entry.save(update_fields=["match"])
		transition_entry_status(winner_entry, TournamentEntry.STATUS_ASSIGNED)

		return tournament
