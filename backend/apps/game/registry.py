from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from datetime import timedelta
from secrets import choice
from threading import Lock
from typing import TYPE_CHECKING

from django.utils import timezone

if TYPE_CHECKING:
	from .consumers import GameRoom


# --- Room code / registry configuration ---
ROOM_CODE_LENGTH = 4
ROOM_CODE_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
OPEN_ROOM_TTL_SECONDS = 10 * 60
FINISHED_ROOM_TTL_SECONDS = 5 * 60

ROOM_STATE_OPEN = "open"
ROOM_STATE_ACTIVE = "active"
ROOM_STATE_FINISHED = "finished"


# --- In-memory room registry entry ---
@dataclass
class RoomRegistryEntry:
	code: str
	created_by_user_id: int
	state: str
	created_at: datetime
	expires_at: datetime | None
	settings: dict[str, object]
	room: "GameRoom | None" = None
	match_id: int | None = None
	allowed_player_slots: dict[int, int] | None = None


ROOM_REGISTRY: dict[str, RoomRegistryEntry] = {}
_REGISTRY_LOCK = Lock()


# --- Expiry helpers ---
def _open_expiry(now):
	return now + timedelta(seconds=OPEN_ROOM_TTL_SECONDS)


def _finished_expiry(now):
	return now + timedelta(seconds=FINISHED_ROOM_TTL_SECONDS)


def _cleanup_expired_locked(now) -> None:
	for code, entry in list(ROOM_REGISTRY.items()):
		if entry.expires_at is not None and entry.expires_at <= now:
			ROOM_REGISTRY.pop(code, None)


# --- Public registry maintenance ---
def cleanup_expired_rooms() -> None:
	with _REGISTRY_LOCK:
		_cleanup_expired_locked(timezone.now())


# --- Room code normalization / creation ---
def normalize_room_code(code: str) -> str:
	return code.strip().upper()


def create_room_entry(created_by_user_id: int, settings: dict[str, object]) -> tuple[RoomRegistryEntry, bool]:
	with _REGISTRY_LOCK:
		now = timezone.now()
		_cleanup_expired_locked(now)

		for entry in ROOM_REGISTRY.values():
			if (
				entry.created_by_user_id == created_by_user_id
				and entry.state == ROOM_STATE_OPEN
				and entry.match_id is None
			):
				return entry, False

		for _ in range(128):
			code = "".join(choice(ROOM_CODE_ALPHABET) for _ in range(ROOM_CODE_LENGTH))
			if code not in ROOM_REGISTRY:
				entry = RoomRegistryEntry(
					code=code,
					created_by_user_id=created_by_user_id,
					state=ROOM_STATE_OPEN,
					created_at=now,
					expires_at=_open_expiry(now),
					settings=dict(settings),
				)
				ROOM_REGISTRY[code] = entry
				return entry, True

	raise RuntimeError("Failed to allocate a unique room code.")


def create_tournament_match_room_entry(
	match_id: int,
	created_by_user_id: int,
	player_slots: dict[int, int],
	settings: dict[str, object],
) -> tuple[RoomRegistryEntry, bool]:
	with _REGISTRY_LOCK:
		now = timezone.now()
		_cleanup_expired_locked(now)

		for entry in ROOM_REGISTRY.values():
			if entry.match_id == match_id and entry.state in {ROOM_STATE_OPEN, ROOM_STATE_ACTIVE}:
				return entry, False

		for _ in range(128):
			code = "".join(choice(ROOM_CODE_ALPHABET) for _ in range(ROOM_CODE_LENGTH))
			if code not in ROOM_REGISTRY:
				entry = RoomRegistryEntry(
					code=code,
					created_by_user_id=created_by_user_id,
					state=ROOM_STATE_OPEN,
					created_at=now,
					expires_at=_open_expiry(now),
					settings=dict(settings),
					match_id=match_id,
					allowed_player_slots=dict(player_slots),
				)
				ROOM_REGISTRY[code] = entry
				return entry, True

	raise RuntimeError("Failed to allocate a unique room code.")


# --- Registry lookups ---
def get_room_entry(code: str) -> RoomRegistryEntry | None:
	normalized = normalize_room_code(code)
	with _REGISTRY_LOCK:
		_cleanup_expired_locked(timezone.now())
		return ROOM_REGISTRY.get(normalized)


# --- Registry lifecycle transitions ---
def set_room_instance(code: str, room: "GameRoom | None") -> RoomRegistryEntry | None:
	entry = get_room_entry(code)
	if entry is None:
		return None

	with _REGISTRY_LOCK:
		existing = ROOM_REGISTRY.get(entry.code)
		if existing is None:
			return None
		existing.room = room
		return existing


def mark_room_open(code: str, room: "GameRoom | None" = None) -> RoomRegistryEntry | None:
	entry = get_room_entry(code)
	if entry is None:
		return None

	with _REGISTRY_LOCK:
		existing = ROOM_REGISTRY.get(entry.code)
		if existing is None:
			return None
		now = timezone.now()
		existing.state = ROOM_STATE_OPEN
		existing.room = room
		existing.expires_at = _open_expiry(now)
		return existing


def mark_room_active(code: str, room: "GameRoom") -> RoomRegistryEntry | None:
	entry = get_room_entry(code)
	if entry is None:
		return None

	with _REGISTRY_LOCK:
		existing = ROOM_REGISTRY.get(entry.code)
		if existing is None:
			return None
		existing.state = ROOM_STATE_ACTIVE
		existing.room = room
		existing.expires_at = None
		return existing


def mark_room_finished(code: str, room: "GameRoom | None" = None) -> RoomRegistryEntry | None:
	entry = get_room_entry(code)
	if entry is None:
		return None

	with _REGISTRY_LOCK:
		existing = ROOM_REGISTRY.get(entry.code)
		if existing is None:
			return None
		now = timezone.now()
		existing.state = ROOM_STATE_FINISHED
		existing.room = room
		existing.expires_at = _finished_expiry(now)
		return existing


def delete_room_entry(code: str) -> None:
	normalized = normalize_room_code(code)
	with _REGISTRY_LOCK:
		ROOM_REGISTRY.pop(normalized, None)
