from django.db import IntegrityError
from django.db.models import ProtectedError
from django.core.exceptions import ValidationError
from django.test import TestCase
from rest_framework.test import APIClient

from apps.game.registry import ROOM_REGISTRY, ROOM_STATE_OPEN
from apps.game.models import Match, MatchParticipant
from apps.game.services import finalize_match_result
from apps.tournaments.models import Tournament, TournamentEntry
from apps.tournaments.services import (
	advance_tournament_after_match,
	can_transition_entry_status,
	generate_tournament_bracket,
	registration_count_can_start,
	transition_entry_status,
)
from apps.users.models import User


class TournamentEntryConstraintTests(TestCase):
	def setUp(self) -> None:
		self.user_one = User.objects.create_user(
			username="tournament_user_one",
			email="tournament_user_one@example.com",
			password="Passw0rd!",
		)
		self.user_two = User.objects.create_user(
			username="tournament_user_two",
			email="tournament_user_two@example.com",
			password="Passw0rd!",
		)
		self.tournament = Tournament.objects.create(name="Spring Cup")

	def test_same_user_cannot_join_same_tournament_twice(self) -> None:
		TournamentEntry.objects.create(tournament=self.tournament, user=self.user_one)

		with self.assertRaises(IntegrityError):
			TournamentEntry.objects.create(tournament=self.tournament, user=self.user_one)

	def test_same_seed_cannot_be_reused_within_tournament(self) -> None:
		TournamentEntry.objects.create(tournament=self.tournament, user=self.user_one, seed=1)

		with self.assertRaises(IntegrityError):
			TournamentEntry.objects.create(tournament=self.tournament, user=self.user_two, seed=1)

	def test_null_seed_can_be_reused(self) -> None:
		TournamentEntry.objects.create(tournament=self.tournament, user=self.user_one, seed=None)
		TournamentEntry.objects.create(tournament=self.tournament, user=self.user_two, seed=None)

		self.assertEqual(TournamentEntry.objects.filter(tournament=self.tournament).count(), 2)


class TournamentConfigurationTests(TestCase):
	def test_default_tournament_configuration(self) -> None:
		tournament = Tournament.objects.create(name="Default Cup")

		self.assertEqual(tournament.min_players, 4)
		self.assertEqual(tournament.max_players, 8)
		self.assertEqual(tournament.start_mode, Tournament.START_MODE_MANUAL)
		self.assertEqual(tournament.seed_mode, Tournament.SEED_MODE_JOIN_ORDER)

	def test_min_players_cannot_exceed_max_players(self) -> None:
		with self.assertRaises(IntegrityError):
			Tournament.objects.create(name="Broken Cup", min_players=16, max_players=8)

	def test_only_supported_bracket_sizes_are_allowed(self) -> None:
		with self.assertRaises(IntegrityError):
			Tournament.objects.create(name="Odd Cup", min_players=6, max_players=16)

	def test_winner_entry_can_point_to_tournament_entry(self) -> None:
		user = User.objects.create_user(
			username="winner_user",
			email="winner_user@example.com",
			password="Passw0rd!",
		)
		tournament = Tournament.objects.create(name="Winner Cup")
		entry = TournamentEntry.objects.create(tournament=tournament, user=user, status=TournamentEntry.STATUS_WON)

		tournament.winner_entry = entry
		tournament.save(update_fields=["winner_entry"])

		tournament.refresh_from_db()
		self.assertEqual(tournament.winner_entry_id, entry.id)

	def test_winner_entry_must_belong_to_same_tournament(self) -> None:
		user = User.objects.create_user(
			username="other_tournament_winner",
			email="other_tournament_winner@example.com",
			password="Passw0rd!",
		)
		tournament = Tournament.objects.create(name="Winner Cup")
		other_tournament = Tournament.objects.create(name="Other Winner Cup")
		entry = TournamentEntry.objects.create(
			tournament=other_tournament,
			user=user,
			status=TournamentEntry.STATUS_WON,
		)

		tournament.winner_entry = entry

		with self.assertRaises(ValidationError):
			tournament.save(update_fields=["winner_entry"])


class TournamentMatchConstraintTests(TestCase):
	def setUp(self) -> None:
		self.tournament = Tournament.objects.create(name="Bracket Cup")

	def test_tournament_match_requires_round_when_tournament_is_set(self) -> None:
		with self.assertRaises(IntegrityError):
			Match.objects.create(status=Match.STATUS_SCHEDULED, tournament=self.tournament)

	def test_tournament_round_requires_tournament(self) -> None:
		with self.assertRaises(IntegrityError):
			Match.objects.create(status=Match.STATUS_SCHEDULED, tournament_round=1)

	def test_match_accepts_tournament_and_round_together(self) -> None:
		match = Match.objects.create(
			status=Match.STATUS_SCHEDULED,
			tournament=self.tournament,
			tournament_round=1,
		)

		self.assertEqual(match.tournament_id, self.tournament.id)
		self.assertEqual(match.tournament_round, 1)

	def test_tournament_with_matches_cannot_be_deleted(self) -> None:
		Match.objects.create(
			status=Match.STATUS_SCHEDULED,
			tournament=self.tournament,
			tournament_round=1,
		)

		with self.assertRaises(ProtectedError):
			self.tournament.delete()


class TournamentEntryStatusTransitionTests(TestCase):
	def setUp(self) -> None:
		self.user = User.objects.create_user(
			username="transition_user",
			email="transition_user@example.com",
			password="Passw0rd!",
		)
		self.tournament = Tournament.objects.create(name="Transition Cup")
		self.entry = TournamentEntry.objects.create(
			tournament=self.tournament,
			user=self.user,
			status=TournamentEntry.STATUS_QUEUED,
		)

	def test_can_transition_from_queued_to_assigned(self) -> None:
		self.assertTrue(
			can_transition_entry_status(
				TournamentEntry.STATUS_QUEUED,
				TournamentEntry.STATUS_ASSIGNED,
			)
		)

	def test_transition_entry_status_updates_status(self) -> None:
		transition_entry_status(self.entry, TournamentEntry.STATUS_ASSIGNED)
		self.entry.refresh_from_db()

		self.assertEqual(self.entry.status, TournamentEntry.STATUS_ASSIGNED)

	def test_invalid_transition_raises_error(self) -> None:
		with self.assertRaises(ValueError):
			transition_entry_status(self.entry, TournamentEntry.STATUS_WON)


class TournamentBracketGenerationTests(TestCase):
	def setUp(self) -> None:
		self.users = [
			User.objects.create_user(
				username=f"bracket_user_{index}",
				email=f"bracket_user_{index}@example.com",
				password="Passw0rd!",
			)
			for index in range(4)
		]
		self.tournament = Tournament.objects.create(
			name="Bracket Cup",
			min_players=4,
			max_players=4,
			start_mode=Tournament.START_MODE_MANUAL,
			seed_mode=Tournament.SEED_MODE_JOIN_ORDER,
		)
		for user in self.users:
			TournamentEntry.objects.create(tournament=self.tournament, user=user)

	def test_registration_count_can_start(self) -> None:
		self.assertTrue(registration_count_can_start(4, 4, 8))
		self.assertFalse(registration_count_can_start(3, 4, 8))

	def test_generate_tournament_bracket_creates_matches_and_assignments(self) -> None:
		tournament = generate_tournament_bracket(self.tournament.id)

		self.assertEqual(tournament.status, Tournament.STATUS_IN_PROGRESS)
		self.assertEqual(Match.objects.filter(tournament=tournament).count(), 3)
		self.assertEqual(Match.objects.filter(tournament=tournament, tournament_round=1).count(), 2)
		self.assertEqual(Match.objects.filter(tournament=tournament, tournament_round=2).count(), 1)
		self.assertEqual(
			TournamentEntry.objects.filter(tournament=tournament, status=TournamentEntry.STATUS_ASSIGNED).count(),
			4,
		)
		self.assertEqual(TournamentEntry.objects.filter(tournament=tournament, match__isnull=False).count(), 4)

	def test_finished_round_one_match_assigns_winner_to_next_round(self) -> None:
		tournament = generate_tournament_bracket(self.tournament.id)
		round_one_matches = list(Match.objects.filter(tournament=tournament, tournament_round=1).order_by("id"))
		final_match = Match.objects.get(tournament=tournament, tournament_round=2)

		finalize_match_result(round_one_matches[0].id, [11, 7], 1)

		winner_entry = TournamentEntry.objects.get(tournament=tournament, user=self.users[0])
		loser_entry = TournamentEntry.objects.get(tournament=tournament, user=self.users[3])
		final_participants = list(MatchParticipant.objects.filter(match=final_match).order_by("team"))

		self.assertEqual(tournament.status, Tournament.STATUS_IN_PROGRESS)
		self.assertEqual(winner_entry.status, TournamentEntry.STATUS_ASSIGNED)
		self.assertEqual(winner_entry.match_id, final_match.id)
		self.assertEqual(loser_entry.status, TournamentEntry.STATUS_ELIMINATED)
		self.assertEqual(len(final_participants), 1)
		self.assertEqual(final_participants[0].user_id, self.users[0].id)
		self.assertEqual(final_participants[0].team, 1)

	def test_finished_round_one_match_corrects_stale_next_round_team_assignment(self) -> None:
		tournament = generate_tournament_bracket(self.tournament.id)
		round_one_matches = list(Match.objects.filter(tournament=tournament, tournament_round=1).order_by("id"))
		final_match = Match.objects.get(tournament=tournament, tournament_round=2)
		winner_entry = TournamentEntry.objects.get(tournament=tournament, user=self.users[0])

		MatchParticipant.objects.create(match=final_match, user=winner_entry.user, team=2)
		finalize_match_result(round_one_matches[0].id, [11, 7], 1)

		final_participant = MatchParticipant.objects.get(match=final_match, user=winner_entry.user)
		winner_entry.refresh_from_db()
		self.assertEqual(final_participant.team, 1)
		self.assertEqual(winner_entry.match_id, final_match.id)
		self.assertEqual(winner_entry.status, TournamentEntry.STATUS_ASSIGNED)

	def test_advance_rejects_malformed_tournament_match_participants(self) -> None:
		tournament = generate_tournament_bracket(self.tournament.id)
		match = Match.objects.filter(tournament=tournament, tournament_round=1).order_by("id").first()
		self.assertIsNotNone(match)
		match = Match.objects.get(id=match.id)
		extra_user = User.objects.create_user(
			username="malformed_extra_player",
			email="malformed_extra_player@example.com",
			password="Passw0rd!",
		)
		MatchParticipant.objects.create(match=match, user=extra_user, team=1)
		match.winner_participant = MatchParticipant.objects.filter(match=match, team=1).order_by("id").first()
		match.save(update_fields=["winner_participant"])

		with self.assertRaises(ValueError):
			advance_tournament_after_match(match.id)

	def test_final_match_completion_finishes_tournament_and_sets_winner(self) -> None:
		tournament = generate_tournament_bracket(self.tournament.id)
		round_one_matches = list(Match.objects.filter(tournament=tournament, tournament_round=1).order_by("id"))
		final_match = Match.objects.get(tournament=tournament, tournament_round=2)

		finalize_match_result(round_one_matches[0].id, [11, 7], 1)
		finalize_match_result(round_one_matches[1].id, [11, 8], 1)
		finalize_match_result(final_match.id, [11, 9], 1)

		tournament.refresh_from_db()
		winner_entry = TournamentEntry.objects.get(tournament=tournament, user=self.users[0])
		finalist_loser_entry = TournamentEntry.objects.get(tournament=tournament, user=self.users[1])
		first_round_loser_entry = TournamentEntry.objects.get(tournament=tournament, user=self.users[2])

		self.assertEqual(tournament.status, Tournament.STATUS_FINISHED)
		self.assertIsNotNone(tournament.ended_at)
		self.assertEqual(tournament.winner_entry_id, winner_entry.id)
		self.assertEqual(winner_entry.status, TournamentEntry.STATUS_WON)
		self.assertEqual(finalist_loser_entry.status, TournamentEntry.STATUS_ELIMINATED)
		self.assertEqual(first_round_loser_entry.status, TournamentEntry.STATUS_ELIMINATED)

	def test_eight_player_bracket_advances_winners_into_correct_semifinals(self) -> None:
		users = [
			User.objects.create_user(
				username=f"eight_player_{index}",
				email=f"eight_player_{index}@example.com",
				password="Passw0rd!",
			)
			for index in range(8)
		]
		tournament = Tournament.objects.create(
			name="Eight Player Cup",
			min_players=8,
			max_players=8,
			start_mode=Tournament.START_MODE_MANUAL,
			seed_mode=Tournament.SEED_MODE_JOIN_ORDER,
		)
		for user in users:
			TournamentEntry.objects.create(tournament=tournament, user=user)

		tournament = generate_tournament_bracket(tournament.id)
		round_one_matches = list(Match.objects.filter(tournament=tournament, tournament_round=1).order_by("id"))
		semifinals = list(Match.objects.filter(tournament=tournament, tournament_round=2).order_by("id"))

		for match in round_one_matches:
			finalize_match_result(match.id, [11, 7], 1)

		semifinal_one_participants = list(MatchParticipant.objects.filter(match=semifinals[0]).order_by("team"))
		semifinal_two_participants = list(MatchParticipant.objects.filter(match=semifinals[1]).order_by("team"))

		self.assertEqual(
			[(participant.user_id, participant.team) for participant in semifinal_one_participants],
			[(users[0].id, 1), (users[1].id, 2)],
		)
		self.assertEqual(
			[(participant.user_id, participant.team) for participant in semifinal_two_participants],
			[(users[2].id, 1), (users[3].id, 2)],
		)


class TournamentApiTests(TestCase):
	def setUp(self) -> None:
		ROOM_REGISTRY.clear()
		self.client = APIClient()
		self.admin = User.objects.create_user(
			username="tournament_admin",
			email="tournament_admin@example.com",
			password="Passw0rd!",
			is_staff=True,
		)
		self.player_one = User.objects.create_user(
			username="player_one",
			email="player_one@example.com",
			password="Passw0rd!",
		)
		self.player_two = User.objects.create_user(
			username="player_two",
			email="player_two@example.com",
			password="Passw0rd!",
		)
		self.player_three = User.objects.create_user(
			username="player_three",
			email="player_three@example.com",
			password="Passw0rd!",
		)
		self.player_four = User.objects.create_user(
			username="player_four",
			email="player_four@example.com",
			password="Passw0rd!",
		)

	def tearDown(self) -> None:
		ROOM_REGISTRY.clear()

	def _force_auth(self, user):
		self.client.force_authenticate(user=user)

	def test_staff_user_can_create_tournament(self) -> None:
		self._force_auth(self.admin)

		response = self.client.post(
			"/api/v1/tournaments",
			{
				"name": "Weekend Cup",
				"min_players": 4,
				"max_players": 8,
				"start_mode": Tournament.START_MODE_MANUAL,
				"seed_mode": Tournament.SEED_MODE_JOIN_ORDER,
			},
			format="json",
		)

		self.assertEqual(response.status_code, 201)
		self.assertEqual(Tournament.objects.count(), 1)
		self.assertEqual(response.json()["status"], Tournament.STATUS_OPEN)

	def test_non_staff_user_cannot_create_tournament(self) -> None:
		self._force_auth(self.player_one)

		response = self.client.post(
			"/api/v1/tournaments",
			{"name": "Weekend Cup", "min_players": 4, "max_players": 8},
			format="json",
		)

		self.assertEqual(response.status_code, 403)

	def test_user_can_register_for_open_tournament(self) -> None:
		tournament = Tournament.objects.create(name="Weekend Cup")
		self._force_auth(self.player_one)

		response = self.client.post(f"/api/v1/tournaments/{tournament.id}/register")

		self.assertEqual(response.status_code, 201)
		self.assertTrue(TournamentEntry.objects.filter(tournament=tournament, user=self.player_one).exists())

	def test_duplicate_registration_is_rejected(self) -> None:
		tournament = Tournament.objects.create(name="Weekend Cup")
		TournamentEntry.objects.create(tournament=tournament, user=self.player_one)
		self._force_auth(self.player_one)

		response = self.client.post(f"/api/v1/tournaments/{tournament.id}/register")

		self.assertEqual(response.status_code, 409)
		self.assertEqual(response.json()["detail"], "User is already registered.")

	def test_registration_is_rejected_when_tournament_is_full(self) -> None:
		tournament = Tournament.objects.create(name="Weekend Cup", min_players=4, max_players=4)
		for user in (self.player_one, self.player_two, self.player_three, self.player_four):
			TournamentEntry.objects.create(tournament=tournament, user=user)
		extra_user = User.objects.create_user(
			username="player_five",
			email="player_five@example.com",
			password="Passw0rd!",
		)
		self._force_auth(extra_user)

		response = self.client.post(f"/api/v1/tournaments/{tournament.id}/register")

		self.assertEqual(response.status_code, 409)
		self.assertEqual(response.json()["detail"], "Tournament is full.")

	def test_registration_is_rejected_for_non_open_tournament(self) -> None:
		tournament = Tournament.objects.create(name="Weekend Cup", status=Tournament.STATUS_IN_PROGRESS)
		self._force_auth(self.player_one)

		response = self.client.post(f"/api/v1/tournaments/{tournament.id}/register")

		self.assertEqual(response.status_code, 409)
		self.assertEqual(response.json()["detail"], "Tournament registration is closed.")

	def test_user_can_unregister_from_open_tournament(self) -> None:
		tournament = Tournament.objects.create(name="Weekend Cup")
		TournamentEntry.objects.create(tournament=tournament, user=self.player_one)
		self._force_auth(self.player_one)

		response = self.client.delete(f"/api/v1/tournaments/{tournament.id}/register")

		self.assertEqual(response.status_code, 204)
		self.assertFalse(TournamentEntry.objects.filter(tournament=tournament, user=self.player_one).exists())

	def test_tournament_detail_includes_entries_and_bracket(self) -> None:
		tournament = Tournament.objects.create(
			name="Weekend Cup",
			min_players=4,
			max_players=4,
			start_mode=Tournament.START_MODE_MANUAL,
		)
		for user in (self.player_one, self.player_two, self.player_three, self.player_four):
			TournamentEntry.objects.create(tournament=tournament, user=user)
		self._force_auth(self.admin)
		self.client.post(f"/api/v1/tournaments/{tournament.id}/start")

		response = self.client.get(f"/api/v1/tournaments/{tournament.id}")

		self.assertEqual(response.status_code, 200)
		payload = response.json()
		self.assertEqual(len(payload["entries"]), 4)
		self.assertEqual(len(payload["bracket"]), 2)
		first_match = payload["bracket"][0]["matches"][0]
		self.assertEqual(first_match["participants"][0]["team"], 1)
		self.assertEqual(first_match["participants"][1]["team"], 2)
		self.assertIn("participant_id", first_match["participants"][0])
		self.assertIn("user_id", first_match["participants"][0])

	def test_auto_start_generates_bracket_when_tournament_fills(self) -> None:
		tournament = Tournament.objects.create(
			name="Auto Cup",
			min_players=4,
			max_players=4,
			start_mode=Tournament.START_MODE_AUTO,
			seed_mode=Tournament.SEED_MODE_JOIN_ORDER,
		)
		for user in (self.player_one, self.player_two, self.player_three):
			TournamentEntry.objects.create(tournament=tournament, user=user)

		self._force_auth(self.player_four)
		response = self.client.post(f"/api/v1/tournaments/{tournament.id}/register")

		self.assertEqual(response.status_code, 201)
		tournament.refresh_from_db()
		self.assertTrue(response.json()["auto_started"])
		self.assertEqual(tournament.status, Tournament.STATUS_IN_PROGRESS)

	def test_start_rejects_tournament_with_insufficient_players(self) -> None:
		tournament = Tournament.objects.create(
			name="Small Cup",
			min_players=4,
			max_players=8,
			start_mode=Tournament.START_MODE_MANUAL,
		)
		for user in (self.player_one, self.player_two):
			TournamentEntry.objects.create(tournament=tournament, user=user)
		self._force_auth(self.admin)

		response = self.client.post(f"/api/v1/tournaments/{tournament.id}/start")

		self.assertEqual(response.status_code, 400)
		self.assertIn("enough registered players", response.json()["detail"])

	def test_assigned_player_can_create_tournament_match_room(self) -> None:
		tournament = Tournament.objects.create(
			name="Weekend Cup",
			status=Tournament.STATUS_IN_PROGRESS,
			min_players=4,
			max_players=4,
		)
		match = Match.objects.create(
			status=Match.STATUS_SCHEDULED,
			tournament=tournament,
			tournament_round=1,
		)
		MatchParticipant.objects.create(match=match, user=self.player_one, team=1)
		MatchParticipant.objects.create(match=match, user=self.player_two, team=2)
		TournamentEntry.objects.create(
			tournament=tournament,
			user=self.player_one,
			status=TournamentEntry.STATUS_ASSIGNED,
			match=match,
		)
		TournamentEntry.objects.create(
			tournament=tournament,
			user=self.player_two,
			status=TournamentEntry.STATUS_ASSIGNED,
			match=match,
		)
		self._force_auth(self.player_one)

		response = self.client.post(f"/api/v1/tournaments/matches/{match.id}/room")

		self.assertEqual(response.status_code, 201)
		self.assertEqual(response.json()["match_id"], match.id)
		entry = ROOM_REGISTRY.get(response.json()["room_code"])
		self.assertIsNotNone(entry)
		self.assertEqual(entry.state, ROOM_STATE_OPEN)
		self.assertEqual(entry.match_id, match.id)
		self.assertEqual(entry.allowed_player_slots, {self.player_one.id: 1, self.player_two.id: 2})

	def test_tournament_match_room_is_reused_for_same_match(self) -> None:
		tournament = Tournament.objects.create(
			name="Weekend Cup",
			status=Tournament.STATUS_IN_PROGRESS,
			min_players=4,
			max_players=4,
		)
		match = Match.objects.create(
			status=Match.STATUS_SCHEDULED,
			tournament=tournament,
			tournament_round=1,
		)
		MatchParticipant.objects.create(match=match, user=self.player_one, team=1)
		MatchParticipant.objects.create(match=match, user=self.player_two, team=2)
		TournamentEntry.objects.create(
			tournament=tournament,
			user=self.player_one,
			status=TournamentEntry.STATUS_ASSIGNED,
			match=match,
		)
		TournamentEntry.objects.create(
			tournament=tournament,
			user=self.player_two,
			status=TournamentEntry.STATUS_ASSIGNED,
			match=match,
		)

		self._force_auth(self.player_one)
		first_response = self.client.post(f"/api/v1/tournaments/matches/{match.id}/room")
		self._force_auth(self.player_two)
		second_response = self.client.post(f"/api/v1/tournaments/matches/{match.id}/room")

		self.assertEqual(first_response.status_code, 201)
		self.assertEqual(second_response.status_code, 200)
		self.assertEqual(first_response.json()["room_code"], second_response.json()["room_code"])

	def test_unassigned_user_cannot_create_tournament_match_room(self) -> None:
		tournament = Tournament.objects.create(
			name="Weekend Cup",
			status=Tournament.STATUS_IN_PROGRESS,
			min_players=4,
			max_players=4,
		)
		match = Match.objects.create(
			status=Match.STATUS_SCHEDULED,
			tournament=tournament,
			tournament_round=1,
		)
		MatchParticipant.objects.create(match=match, user=self.player_one, team=1)
		MatchParticipant.objects.create(match=match, user=self.player_two, team=2)
		TournamentEntry.objects.create(
			tournament=tournament,
			user=self.player_one,
			status=TournamentEntry.STATUS_ASSIGNED,
			match=match,
		)
		TournamentEntry.objects.create(
			tournament=tournament,
			user=self.player_two,
			status=TournamentEntry.STATUS_ASSIGNED,
			match=match,
		)
		self._force_auth(self.player_three)

		response = self.client.post(f"/api/v1/tournaments/matches/{match.id}/room")

		self.assertEqual(response.status_code, 403)
		self.assertEqual(response.json()["detail"], "You are not assigned to this tournament match.")

	def test_finished_tournament_match_cannot_create_room(self) -> None:
		tournament = Tournament.objects.create(
			name="Weekend Cup",
			status=Tournament.STATUS_IN_PROGRESS,
			min_players=4,
			max_players=4,
		)
		match = Match.objects.create(
			status=Match.STATUS_FINISHED,
			tournament=tournament,
			tournament_round=1,
		)
		MatchParticipant.objects.create(match=match, user=self.player_one, team=1)
		MatchParticipant.objects.create(match=match, user=self.player_two, team=2)
		TournamentEntry.objects.create(
			tournament=tournament,
			user=self.player_one,
			status=TournamentEntry.STATUS_ASSIGNED,
			match=match,
		)
		TournamentEntry.objects.create(
			tournament=tournament,
			user=self.player_two,
			status=TournamentEntry.STATUS_ASSIGNED,
			match=match,
		)
		self._force_auth(self.player_one)

		response = self.client.post(f"/api/v1/tournaments/matches/{match.id}/room")

		self.assertEqual(response.status_code, 409)
		self.assertEqual(response.json()["detail"], "Tournament match is already finished.")
