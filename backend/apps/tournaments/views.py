from collections import defaultdict

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.game.registry import OPEN_ROOM_TTL_SECONDS
from apps.game.models import Match

from .models import Tournament, TournamentEntry
from .services import create_or_reuse_tournament_match_room, generate_tournament_bracket, registration_count_can_start


class TournamentCreateSerializer(serializers.ModelSerializer):
	class Meta:
		model = Tournament
		fields = ("name", "min_players", "max_players", "start_mode", "seed_mode")


def _participant_payload(participant):
	return {
		"participant_id": participant.id,
		"user_id": participant.user_id,
		"username": participant.user.username,
		"team": participant.team,
		"score": participant.score,
		"result": participant.result,
	}


def _match_payload(match):
	return {
		"id": match.id,
		"round": match.tournament_round,
		"status": match.status,
		"winner_participant_id": match.winner_participant_id,
		"participants": [
			_participant_payload(participant)
			for participant in match.participants.order_by("team", "id")
		],
	}


def _entry_payload(entry):
	return {
		"id": entry.id,
		"user": {
			"id": entry.user_id,
			"username": entry.user.username,
		},
		"seed": entry.seed,
		"status": entry.status,
		"match_id": entry.match_id,
		"created_at": entry.created_at,
	}


def _tournament_payload(tournament, request_user=None, include_entries=False, include_bracket=False):
	entry_queryset = tournament.entries.select_related("user").order_by("seed", "created_at", "id")
	entry_count = entry_queryset.count()
	payload = {
		"id": tournament.id,
		"name": tournament.name,
		"status": tournament.status,
		"min_players": tournament.min_players,
		"max_players": tournament.max_players,
		"start_mode": tournament.start_mode,
		"seed_mode": tournament.seed_mode,
		"winner_entry_id": tournament.winner_entry_id,
		"registered_count": entry_count,
		"can_register": tournament.status == Tournament.STATUS_OPEN and entry_count < tournament.max_players,
		"can_start": tournament.status == Tournament.STATUS_OPEN
		and registration_count_can_start(entry_count, tournament.min_players, tournament.max_players),
		"created_at": tournament.created_at,
		"started_at": tournament.started_at,
		"ended_at": tournament.ended_at,
	}
	if request_user and request_user.is_authenticated:
		payload["is_registered"] = entry_queryset.filter(user=request_user).exists()
	else:
		payload["is_registered"] = False

	if include_entries:
		payload["entries"] = [_entry_payload(entry) for entry in entry_queryset]

	if include_bracket:
		bracket_queryset = (
			Match.objects.filter(tournament_id=tournament.id)
			.select_related("winner_participant")
			.prefetch_related("participants__user")
			.order_by("tournament_round", "id")
		)
		rounds = defaultdict(list)
		for match in bracket_queryset:
			rounds[match.tournament_round].append(_match_payload(match))
		payload["bracket"] = [
			{"round": round_number, "matches": rounds[round_number]}
			for round_number in sorted(rounds)
		]

	return payload


def _staff_forbidden_response():
	return Response({"detail": "Admin access required."}, status=status.HTTP_403_FORBIDDEN)


class TournamentListCreateView(APIView):
	permission_classes = [IsAuthenticatedOrReadOnly]

	def get(self, request):
		tournaments = Tournament.objects.order_by("-created_at")
		return Response(
			[_tournament_payload(tournament, request.user) for tournament in tournaments]
		)

	def post(self, request):
		if not request.user.is_authenticated or not request.user.is_staff:
			return _staff_forbidden_response()

		serializer = TournamentCreateSerializer(data=request.data)
		serializer.is_valid(raise_exception=True)
		tournament = Tournament(**serializer.validated_data)
		tournament.save()
		return Response(
			_tournament_payload(tournament, request.user),
			status=status.HTTP_201_CREATED,
		)


class TournamentDetailView(APIView):
	permission_classes = [AllowAny]

	def get(self, request, tournament_id):
		try:
			tournament = Tournament.objects.get(id=tournament_id)
		except Tournament.DoesNotExist:
			return Response({"detail": "Tournament not found."}, status=status.HTTP_404_NOT_FOUND)

		return Response(
			_tournament_payload(
				tournament,
				request.user,
				include_entries=True,
				include_bracket=True,
			)
		)


class TournamentRegistrationView(APIView):
	permission_classes = [IsAuthenticated]

	def post(self, request, tournament_id):
		with transaction.atomic():
			try:
				tournament = Tournament.objects.select_for_update().get(id=tournament_id)
			except Tournament.DoesNotExist:
				return Response({"detail": "Tournament not found."}, status=status.HTTP_404_NOT_FOUND)

			if tournament.status != Tournament.STATUS_OPEN:
				return Response({"detail": "Tournament registration is closed."}, status=status.HTTP_409_CONFLICT)

			if TournamentEntry.objects.filter(tournament=tournament, user=request.user).exists():
				return Response({"detail": "User is already registered."}, status=status.HTTP_409_CONFLICT)

			registered_count = TournamentEntry.objects.select_for_update().filter(tournament=tournament).count()
			if registered_count >= tournament.max_players:
				return Response({"detail": "Tournament is full."}, status=status.HTTP_409_CONFLICT)

			try:
				entry = TournamentEntry.objects.create(tournament=tournament, user=request.user)
			except IntegrityError:
				return Response({"detail": "User is already registered."}, status=status.HTTP_409_CONFLICT)

			registered_count += 1
			auto_started = False
			if (
				tournament.start_mode == Tournament.START_MODE_AUTO
				and registered_count == tournament.max_players
			):
				try:
					tournament = generate_tournament_bracket(tournament.id)
				except ValueError as exc:
					transaction.set_rollback(True)
					return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
				entry.refresh_from_db()
				auto_started = True

		return Response(
			{
				"registered": True,
				"auto_started": auto_started,
				"entry": _entry_payload(entry),
				"tournament": _tournament_payload(tournament, request.user, include_entries=True, include_bracket=True),
			},
			status=status.HTTP_201_CREATED,
		)

	def delete(self, request, tournament_id):
		with transaction.atomic():
			try:
				tournament = Tournament.objects.select_for_update().get(id=tournament_id)
			except Tournament.DoesNotExist:
				return Response({"detail": "Tournament not found."}, status=status.HTTP_404_NOT_FOUND)

			if tournament.status != Tournament.STATUS_OPEN:
				return Response({"detail": "Tournament registration is closed."}, status=status.HTTP_409_CONFLICT)

			try:
				entry = TournamentEntry.objects.select_for_update().get(
					tournament=tournament,
					user=request.user,
				)
			except TournamentEntry.DoesNotExist:
				return Response({"detail": "Registration not found."}, status=status.HTTP_404_NOT_FOUND)

			entry.delete()
		return Response(status=status.HTTP_204_NO_CONTENT)


class TournamentStartView(APIView):
	permission_classes = [IsAuthenticated]

	def post(self, request, tournament_id):
		if not request.user.is_staff:
			return _staff_forbidden_response()

		try:
			tournament = generate_tournament_bracket(tournament_id)
		except Tournament.DoesNotExist:
			return Response({"detail": "Tournament not found."}, status=status.HTTP_404_NOT_FOUND)
		except ValueError as exc:
			return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

		return Response(
			_tournament_payload(
				tournament,
				request.user,
				include_entries=True,
				include_bracket=True,
			)
		)


class TournamentMatchRoomView(APIView):
	permission_classes = [IsAuthenticated]

	def post(self, request, match_id):
		try:
			entry, created = create_or_reuse_tournament_match_room(match_id, request.user.id)
		except Match.DoesNotExist:
			return Response({"detail": "Match not found."}, status=status.HTTP_404_NOT_FOUND)
		except PermissionError:
			return Response({"detail": "You are not assigned to this tournament match."}, status=status.HTTP_403_FORBIDDEN)
		except ValueError as exc:
			return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)

		expires_in_seconds = OPEN_ROOM_TTL_SECONDS
		if entry.expires_at is not None:
			expires_in_seconds = max(0, int((entry.expires_at - timezone.now()).total_seconds()))
		return Response(
			{
				"room_code": entry.code,
				"status": entry.state,
				"expires_in_seconds": expires_in_seconds,
				"match_id": entry.match_id,
			},
			status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
		)
