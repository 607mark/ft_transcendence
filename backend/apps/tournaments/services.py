import math
import random

from django.db import transaction
from django.utils import timezone

from apps.game.models import Match, MatchParticipant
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
