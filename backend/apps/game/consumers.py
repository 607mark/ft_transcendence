from __future__ import annotations

import asyncio
import json
import logging
from contextlib import suppress
from dataclasses import dataclass
from typing import Any

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from rest_framework.authtoken.models import Token

from .engine.engine import GameEngine, GameInputs
from .engine.paddle import PaddleInput
from .registry import (
	ROOM_STATE_FINISHED,
	ROOM_STATE_OPEN,
	cleanup_expired_rooms,
	get_room_entry,
	mark_room_active,
	mark_room_finished,
	mark_room_open,
	normalize_room_code,
	set_room_instance,
)
from .services import activate_existing_match, create_active_match, default_game_settings, finalize_match_result

logger = logging.getLogger(__name__)

# --- Online loop / room lifecycle timing ---
TICK_RATE = 60
TICK_INTERVAL = 1 / TICK_RATE
DISCONNECT_GRACE_PERIOD = 10.0
HANDSHAKE_TIMEOUT_SECONDS = 5.0

# --- WebSocket input -> engine input mapping ---
INPUT_ACTIONS: dict[str, PaddleInput] = {
	"paddle_up": "up",
	"paddle_down": "down",
	"paddle_stop": "stop",
}


@dataclass
class PlayerSession:
	user_id: int
	player_number: int
	consumer: "GameConsumer | None"
	username: str = ""
	input_action: PaddleInput = "stop"
	connected: bool = True


class RoomFullError(Exception):
	pass


class DuplicateConnectionError(Exception):
	pass


class InvalidResumeError(Exception):
	pass


class RoomAccessDeniedError(Exception):
	pass


# --- Resume payload validation ---
def validate_resume_payload(resume: Any) -> dict[str, Any] | None:
	if resume is None:
		return None
	if not isinstance(resume, dict):
		raise InvalidResumeError("Resume payload must be an object or null.")

	last_tick = resume.get("last_tick")
	if last_tick is not None and (not isinstance(last_tick, int) or last_tick < 0):
		raise InvalidResumeError("resume.last_tick must be a non-negative integer.")

	player_number = resume.get("player_number")
	if player_number is not None and player_number not in (1, 2):
		raise InvalidResumeError("resume.player_number must be 1 or 2.")

	return resume


class GameRoom:
	def __init__(
		self,
		room_id: str,
		settings: dict[str, object] | None = None,
		current_match_id: int | None = None,
		fixed_player_slots: dict[int, int] | None = None,
	):
		self.room_id = normalize_room_code(room_id)
		self.settings = default_game_settings()
		if settings is not None:
			self.settings.update(settings)
		self.engine = GameEngine(
			ball_speed=int(self.settings["ball_speed"]),
			paddle_speed=int(self.settings["paddle_speed"]),
		)
		self.players: dict[int, PlayerSession] = {}
		self.disconnect_tasks: dict[int, asyncio.Task[None]] = {}
		self.current_match_id: int | None = current_match_id
		self.fixed_player_slots = dict(fixed_player_slots) if fixed_player_slots is not None else None
		self.running = False
		self.loop_task: asyncio.Task[None] | None = None

	@property
	def active_player_count(self) -> int:
		return sum(1 for session in self.players.values() if session.connected)

	def _next_player_number(self) -> int | None:
		used_numbers = {session.player_number for session in self.players.values()}
		for candidate in (1, 2):
			if candidate not in used_numbers:
				return candidate
		return None

	def _build_inputs(self) -> GameInputs:
		inputs: GameInputs = {"p1": "stop", "p2": "stop"}
		for session in self.players.values():
			if session.connected:
				inputs[f"p{session.player_number}"] = session.input_action
		return inputs

	def _room_status_for_join(self, resumed: bool) -> str:
		if self.active_player_count < 2:
			return "waiting"
		if resumed or self.engine.tick > 0:
			return "playing"
		return "ready"

	def _cancel_disconnect_timeout(self, user_id: int) -> None:
		task = self.disconnect_tasks.pop(user_id, None)
		if task is not None:
			if task is asyncio.current_task():
				self.disconnect_tasks[user_id] = task
				return
			task.cancel()

	def _cleanup_if_empty(self) -> None:
		if not self.players:
			# Room registry stays alive after players leave so the same code
			# cannot silently recreate a fresh match on reload.
			if self.engine.status == "finished":
				mark_room_finished(self.room_id, None)
			elif self.current_match_id is not None and self.fixed_player_slots is None:
				mark_room_finished(self.room_id, None)
			else:
				mark_room_open(self.room_id, None)

	# --- Match finalization / room-state transitions ---
	async def _finish_match(self, winner: int, reason: str) -> None:
		self._cancel_all_disconnect_timeouts()
		self.engine.status = "finished"
		self.engine.winner = winner
		await self.stop_loop()
		mark_room_finished(self.room_id, self)
		match_id = self.current_match_id
		try:
			if match_id is not None:
				await finalize_match_record(match_id, list(self.engine.score), winner)
		except Exception:
			logger.exception("Failed to finalize match record", extra={"match_id": match_id, "room_id": self.room_id})
		finally:
			self.current_match_id = None
		await self.broadcast(
			{
				"type": "match_end",
				"winner": winner,
				"final_score": list(self.engine.score),
				"reason": reason,
			}
		)

	def _cancel_all_disconnect_timeouts(self) -> None:
		for user_id in list(self.disconnect_tasks):
			self._cancel_disconnect_timeout(user_id)

	def _active_opponent_for(self, user_id: int) -> PlayerSession | None:
		for session in self.players.values():
			if session.user_id != user_id and session.connected:
				return session
		return None

	async def _start_disconnect_timeout(self, user_id: int) -> None:
		self._cancel_disconnect_timeout(user_id)
		self.disconnect_tasks[user_id] = asyncio.create_task(self._disconnect_timeout(user_id))

	async def _disconnect_timeout(self, user_id: int) -> None:
		try:
			await asyncio.sleep(DISCONNECT_GRACE_PERIOD)
			session = self.players.get(user_id)
			if session is None or session.connected or self.engine.status == "finished":
				return

			opponent = self._active_opponent_for(user_id)
			self.players.pop(user_id, None)

			if opponent is not None:
				await self._finish_match(opponent.player_number, "disconnect_timeout")
			else:
				self._cleanup_if_empty()
		except asyncio.CancelledError:
			raise
		finally:
			self.disconnect_tasks.pop(user_id, None)

	async def join(self, consumer: "GameConsumer", user_id: int, resume: dict[str, Any] | None, username: str = "") -> dict[str, Any]:
		resume_requested = resume is not None
		resumed = False
		session = self.players.get(user_id)

		if session is not None:
			if resume_requested and resume.get("player_number") not in (None, session.player_number):
				raise InvalidResumeError("resume.player_number does not match the existing player slot.")

			if session.connected and not resume_requested:
				raise DuplicateConnectionError("User is already connected.")

			if session.connected and resume_requested and session.consumer is not None and session.consumer is not consumer:
				session.consumer.closed_by_replacement = True
				await session.consumer.close()

			# Auto-resume: if the user is disconnected and reconnects without
			# a resume payload, allow it — the auth token already proves
			# identity.  A fresh browser tab won't have the last_tick data
			# the resume payload carries, but it should still rejoin.
			was_disconnected = not session.connected

			self._cancel_disconnect_timeout(user_id)
			session.consumer = consumer
			session.connected = True
			session.username = username or session.username
			session.input_action = "stop"
			resumed = resume_requested or was_disconnected
		else:
			if self.fixed_player_slots is not None:
				player_number = self.fixed_player_slots.get(user_id)
				if player_number is None:
					raise RoomAccessDeniedError("You are not assigned to this tournament match.")
			else:
				player_number = self._next_player_number()

			if resume_requested:
				raise InvalidResumeError("Resume requested but no existing session was found for this room.")
			if player_number is None:
				raise RoomFullError("Room is full.")

			session = PlayerSession(
				user_id=user_id,
				player_number=player_number,
				consumer=consumer,
				username=username,
			)
			self.players[user_id] = session

		room_status = self._room_status_for_join(resumed)
		if self.active_player_count == 2 and not self.running and self.engine.status != "finished":
			await self.start_loop()

		return {
			"player_number": session.player_number,
			"connected_players": self.active_player_count,
			"room_status": room_status,
			"resumed": resumed,
			"settings": dict(self.settings),
			"player_names": self._player_names_payload(),
		}

	async def start_loop(self) -> None:
		if self.running:
			return
		if self.current_match_id is None:
			self.current_match_id = await create_match_record(self._player_slots())
		else:
			await activate_match_record(self.current_match_id, self._player_slots())
		mark_room_active(self.room_id, self)
		self.running = True
		self.loop_task = asyncio.create_task(self._game_loop())

	async def stop_loop(self) -> None:
		self.running = False
		if self.loop_task is None or self.loop_task.done():
			self.loop_task = None
			return
		if asyncio.current_task() is self.loop_task:
			return
		self.loop_task.cancel()
		with suppress(asyncio.CancelledError):
			await self.loop_task
		self.loop_task = None

	async def set_input(self, user_id: int, action: PaddleInput) -> None:
		session = self.players.get(user_id)
		if session is None or not session.connected:
			return
		session.input_action = action

	async def remove_player(self, user_id: int, reason: str) -> None:
		session = self.players.pop(user_id, None)
		if session is None:
			return
		self._cancel_disconnect_timeout(user_id)
		await self.stop_loop()
		await self.broadcast(
			{
				"type": "disconnect",
				"player_number": session.player_number,
				"reason": reason,
			}
		)
		opponent = self._active_opponent_for(user_id)
		if opponent is not None and self.engine.status != "finished":
			await self._finish_match(opponent.player_number, "left_match")
		self._cleanup_if_empty()

	async def mark_disconnected(self, user_id: int, reason: str) -> None:
		session = self.players.get(user_id)
		if session is None or not session.connected:
			return
		session.connected = False
		session.consumer = None
		session.input_action = "stop"
		await self.stop_loop()
		await self.broadcast(
			{
				"type": "disconnect",
				"player_number": session.player_number,
				"reason": reason,
			}
		)
		if self.engine.status != "finished":
			await self._start_disconnect_timeout(user_id)
		else:
			self.players.pop(user_id, None)
			self._cleanup_if_empty()

	async def send_state_to(self, consumer: "GameConsumer") -> None:
		await consumer.send_json(self._state_payload())

	def _player_slots(self) -> list[tuple[int, int]]:
		return sorted(
			[
				(session.player_number, session.user_id)
				for session in self.players.values()
			],
			key=lambda item: item[0],
		)

	def _player_names_payload(self) -> dict[str, str]:
		return {
			str(session.player_number): session.username or f"Player {session.player_number}"
			for session in self.players.values()
		}

	def _state_payload(self) -> dict[str, Any]:
		state = self.engine.get_state()
		return {
			"type": "state",
			"player_names": self._player_names_payload(),
			**state,
		}

	async def broadcast(self, payload: dict[str, Any]) -> None:
		for session in self.players.values():
			if session.connected and session.consumer is not None:
				await session.consumer.send_json(payload)

	async def _game_loop(self) -> None:
		try:
			while self.running and self.active_player_count == 2:
				start_time = asyncio.get_running_loop().time()
				previous_score = tuple(self.engine.score)
				self.engine.update(TICK_INTERVAL, self._build_inputs())
				current_score = tuple(self.engine.score)

				if current_score != previous_score:
					scorer = 1 if current_score[0] > previous_score[0] else 2
					await self.broadcast(
						{
							"type": "score",
							"scorer": scorer,
							"score": list(current_score),
							"next_serve": self.engine.next_serve,
						}
					)

				await self.broadcast(self._state_payload())

				if self.engine.status == "finished":
					await self._finish_match(self.engine.winner or 1, "score")
					return

				elapsed = asyncio.get_running_loop().time() - start_time
				await asyncio.sleep(max(0, TICK_INTERVAL - elapsed))
		except asyncio.CancelledError:
			raise
		finally:
			self.running = False
			self.loop_task = None


@database_sync_to_async
def get_user_from_token(token_key: str) -> tuple[int, str] | None:
	token = Token.objects.select_related("user").filter(key=token_key).first()
	if token is None:
		return None
	return (token.user_id, token.user.username)


@database_sync_to_async
def create_match_record(player_slots: list[tuple[int, int]]) -> int:
	return create_active_match(player_slots)


@database_sync_to_async
def activate_match_record(match_id: int, player_slots: list[tuple[int, int]]) -> int:
	return activate_existing_match(match_id, player_slots)


@database_sync_to_async
def finalize_match_record(match_id: int, final_score: list[int], winner_player_number: int) -> None:
	finalize_match_result(match_id, final_score, winner_player_number)


def parse_input_action(action: str) -> PaddleInput:
	try:
		return INPUT_ACTIONS[action]
	except KeyError as exc:
		raise ValueError(f"Unknown action value: {action}") from exc


class GameConsumer(AsyncWebsocketConsumer):
	# --- WebSocket connection / handshake flow ---
	async def connect(self) -> None:
		self.room_id = self.scope["url_route"]["kwargs"]["room_id"].upper()
		self.user_id: int | None = None
		self.joined = False
		self.closed_by_leave = False
		self.closed_by_replacement = False
		await self.accept()
		self.handshake_timeout_task = asyncio.create_task(self._enforce_handshake_timeout())

	def _cancel_handshake_timeout(self) -> None:
		task = getattr(self, "handshake_timeout_task", None)
		if task is not None and not task.done():
			task.cancel()

	async def _enforce_handshake_timeout(self) -> None:
		try:
			await asyncio.sleep(HANDSHAKE_TIMEOUT_SECONDS)
			if self.joined:
				return
			await self.send_json(
				{
					"type": "error",
					"code": "HANDSHAKE_TIMEOUT",
					"message": "Connect handshake timed out.",
				}
			)
			await self.close()
		except asyncio.CancelledError:
			raise

	async def disconnect(self, close_code: int) -> None:
		self._cancel_handshake_timeout()
		if self.closed_by_leave or self.closed_by_replacement or not self.joined or self.user_id is None:
			return
		entry = get_room_entry(self.room_id)
		room = entry.room if entry is not None else None
		if room is not None:
			await room.mark_disconnected(self.user_id, "socket_closed")

	async def receive(self, text_data: str | None = None, bytes_data: bytes | None = None) -> None:
		if not text_data:
			await self.send_json(
				{
					"type": "error",
					"code": "INVALID_PAYLOAD",
					"message": "Text payload is required.",
				}
			)
			return

		try:
			message = json.loads(text_data)
		except json.JSONDecodeError:
			await self.send_json(
				{
					"type": "error",
					"code": "INVALID_JSON",
					"message": "Payload must be valid JSON.",
				}
			)
			return

		if not self.joined:
			await self._handle_connect(message)
			return

		message_type = message.get("type")
		if message_type == "input":
			await self._handle_input(message)
			return
		if message_type == "leave":
			await self._handle_leave()
			return

		await self.send_json(
			{
				"type": "error",
				"code": "UNSUPPORTED_EVENT",
				"message": "Unsupported event type.",
			}
		)

	async def _handle_connect(self, message: dict[str, Any]) -> None:
		if message.get("type") != "connect":
			await self.send_json(
				{
					"type": "error",
					"code": "HANDSHAKE_REQUIRED",
					"message": "First message must be a connect event.",
				}
			)
			await self.close()
			return

		try:
			resume = validate_resume_payload(message.get("resume"))
		except InvalidResumeError as exc:
			await self.send_json(
				{
					"type": "error",
					"code": "INVALID_RESUME",
					"message": str(exc),
				}
			)
			await self.close()
			return

		token = message.get("token")
		if not isinstance(token, str) or not token:
			await self.send_json(
				{
					"type": "error",
					"code": "AUTH_REQUIRED",
					"message": "A valid auth token is required.",
				}
			)
			await self.close()
			return

		user_info = await get_user_from_token(token)
		if user_info is None:
			await self.send_json(
				{
					"type": "error",
					"code": "AUTH_INVALID",
					"message": "Invalid auth token.",
				}
			)
			await self.close()
			return

		user_id, username = user_info
		cleanup_expired_rooms()
		entry = get_room_entry(self.room_id)
		if entry is None:
			await self.send_json(
				{
					"type": "error",
					"code": "ROOM_NOT_FOUND",
					"message": "Room code does not exist.",
				}
			)
			await self.close()
			return
		if entry.state == ROOM_STATE_FINISHED:
			await self.send_json(
				{
					"type": "error",
					"code": "ROOM_CLOSED",
					"message": "This room is no longer joinable.",
				}
			)
			await self.close()
			return

		room = entry.room
		if room is None:
			# A room code must already exist in the registry. The WebSocket
			# connection may attach the first live GameRoom instance to it,
			# but it must not create arbitrary codes on demand.
			if entry.state != ROOM_STATE_OPEN:
				await self.send_json(
					{
						"type": "error",
						"code": "ROOM_CLOSED",
						"message": "This room is not available right now.",
					}
				)
				await self.close()
				return
			room = GameRoom(
				self.room_id,
				entry.settings,
				current_match_id=entry.match_id,
				fixed_player_slots=entry.allowed_player_slots,
			)
			set_room_instance(self.room_id, room)
		try:
			join_payload = await room.join(self, user_id, resume, username=username)
		except RoomFullError:
			await self.send_json(
				{
					"type": "error",
					"code": "ROOM_FULL",
					"message": "This room already has two players.",
				}
			)
			await self.close()
			return
		except DuplicateConnectionError:
			await self.send_json(
				{
					"type": "error",
					"code": "DUPLICATE_CONNECTION",
					"message": "This player is already connected. Use resume to replace the current socket.",
				}
			)
			await self.close()
			return
		except InvalidResumeError as exc:
			await self.send_json(
				{
					"type": "error",
					"code": "INVALID_RESUME",
					"message": str(exc),
				}
			)
			await self.close()
			return
		except RoomAccessDeniedError as exc:
			await self.send_json(
				{
					"type": "error",
					"code": "ROOM_FORBIDDEN",
					"message": str(exc),
				}
			)
			await self.close()
			return
		except ValueError as exc:
			if room.fixed_player_slots is not None:
				mark_room_finished(self.room_id, None)
			await self.send_json(
				{
					"type": "error",
					"code": "ROOM_CLOSED",
					"message": str(exc),
				}
			)
			await self.close()
			return

		self.user_id = user_id
		self.joined = True
		self._cancel_handshake_timeout()
		await self.send_json({"type": "join", **join_payload})

		if join_payload["connected_players"] == 2 or join_payload["resumed"]:
			await room.send_state_to(self)

	# --- Post-handshake events ---
	async def _handle_input(self, message: dict[str, Any]) -> None:
		if self.user_id is None:
			await self.send_json(
				{
					"type": "error",
					"code": "AUTH_REQUIRED",
					"message": "Connect handshake is required before sending input.",
				}
			)
			return

		action = message.get("action")
		if not isinstance(action, str):
			await self.send_json(
				{
					"type": "error",
					"code": "INVALID_ACTION",
					"message": "Input action must be a string.",
				}
			)
			return

		try:
			engine_action = parse_input_action(action)
		except ValueError:
			await self.send_json(
				{
					"type": "error",
					"code": "INVALID_ACTION",
					"message": "Unknown action value.",
				}
			)
			return

		entry = get_room_entry(self.room_id)
		room = entry.room if entry is not None else None
		if room is not None:
			await room.set_input(self.user_id, engine_action)

	async def _handle_leave(self) -> None:
		if self.user_id is None:
			return
		entry = get_room_entry(self.room_id)
		room = entry.room if entry is not None else None
		if room is not None:
			await room.remove_player(self.user_id, "leave")
		self.closed_by_leave = True
		await self.close()

	async def send_json(self, content: dict[str, Any], close: bool = False) -> None:
		await self.send(text_data=json.dumps(content), close=close)
