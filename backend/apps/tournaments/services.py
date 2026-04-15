from apps.tournaments.models import TournamentEntry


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
