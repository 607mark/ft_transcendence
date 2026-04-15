from django.db import IntegrityError
from django.test import TestCase

from apps.tournaments.models import Tournament, TournamentEntry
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
