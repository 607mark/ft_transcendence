from django.db import IntegrityError
from django.db.models import ProtectedError
from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.game.models import Match
from apps.tournaments.models import Tournament, TournamentEntry
from apps.tournaments.services import can_transition_entry_status, transition_entry_status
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
