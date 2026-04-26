from django.utils import timezone
from django.db.models import F
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Match, MatchParticipant, UserStats
from .registry import OPEN_ROOM_TTL_SECONDS, create_room_entry
from .services import GAME_SETTINGS_BOUNDS, get_user_game_settings, save_user_game_settings


class StatsQuerySerializer(serializers.Serializer):
	MODE_ALL = "all"
	MODE_ONLINE = "online"
	MODE_TOURNAMENT = "tournament"
	MODE_CHOICES = (
		(MODE_ALL, "All"),
		(MODE_ONLINE, "Online"),
		(MODE_TOURNAMENT, "Tournament"),
	)

	mode = serializers.ChoiceField(choices=MODE_CHOICES, required=False, default=MODE_ALL)
	limit = serializers.IntegerField(required=False, min_value=1, max_value=100, default=10)


class LeaderboardView(APIView):
	permission_classes = [AllowAny]

	def get(self, request):
		query = StatsQuerySerializer(data=request.query_params)
		query.is_valid(raise_exception=True)

		mode = query.validated_data["mode"]
		limit = query.validated_data["limit"]
		wins_field, losses_field, last_match_field = _leaderboard_field_names(mode)

		queryset = UserStats.objects.select_related("user")
		queryset = queryset.exclude(**{wins_field: 0, losses_field: 0})
		queryset = queryset.order_by(
			f"-{wins_field}",
			losses_field,
			F(last_match_field).desc(nulls_last=True),
			"user__username",
		)[:limit]

		results = [
			_build_leaderboard_row(stats, mode)
			for stats in queryset
		]
		return Response(
			{
				"mode": mode,
				"count": len(results),
				"results": results,
			}
		)


def _leaderboard_field_names(mode: str) -> tuple[str, str, str]:
	if mode == StatsQuerySerializer.MODE_ONLINE:
		return ("online_wins", "online_losses", "online_last_match_at")
	if mode == StatsQuerySerializer.MODE_TOURNAMENT:
		return ("tournament_wins", "tournament_losses", "tournament_last_match_at")
	return ("wins", "losses", "last_match_at")


def _build_leaderboard_row(stats: UserStats, mode: str) -> dict[str, object]:
	wins_field, losses_field, last_match_field = _leaderboard_field_names(mode)
	wins = getattr(stats, wins_field)
	losses = getattr(stats, losses_field)
	total_games = wins + losses
	win_rate = round(wins / total_games, 3) if total_games else 0.0

	return {
		"user_id": stats.user_id,
		"username": stats.user.username,
		"wins": wins,
		"losses": losses,
		"win_rate": win_rate,
		"last_match_at": getattr(stats, last_match_field),
	}


class MatchHistoryView(APIView):
	permission_classes = [IsAuthenticated]

	def get(self, request):
		query = StatsQuerySerializer(data=request.query_params)
		query.is_valid(raise_exception=True)

		mode = query.validated_data["mode"]
		limit = query.validated_data["limit"]

		queryset = (
			MatchParticipant.objects.select_related("match", "user")
			.filter(
				user=request.user,
				match__status=Match.STATUS_FINISHED,
				match__ended_at__isnull=False,
			)
			.exclude(result__isnull=True)
			.prefetch_related("match__participants__user")
		)
		if mode == StatsQuerySerializer.MODE_ONLINE:
			queryset = queryset.filter(match__tournament__isnull=True)
		elif mode == StatsQuerySerializer.MODE_TOURNAMENT:
			queryset = queryset.filter(match__tournament__isnull=False)

		queryset = queryset.order_by(
			F("match__ended_at").desc(nulls_last=True),
			"-match_id",
		)[:limit]
		results = [_build_history_row(participant) for participant in queryset]
		return Response(
			{
				"mode": mode,
				"count": len(results),
				"results": results,
			}
		)


def _build_history_row(participant: MatchParticipant) -> dict[str, object]:
	match = participant.match
	opponent = next(
		(other for other in match.participants.all() if other.user_id != participant.user_id),
		None,
	)
	mode = StatsQuerySerializer.MODE_TOURNAMENT if match.tournament_id is not None else StatsQuerySerializer.MODE_ONLINE

	return {
		"match_id": match.id,
		"ended_at": match.ended_at,
		"mode": mode,
		"result": participant.result,
		"my_score": participant.score,
		"opponent_score": opponent.score if opponent is not None else None,
		"opponent": (
			{
				"user_id": opponent.user_id,
				"username": opponent.user.username,
			}
			if opponent is not None
			else None
		),
	}


class StatsSummaryView(APIView):
	permission_classes = [IsAuthenticated]

	def get(self, request):
		stats = UserStats.objects.filter(user=request.user).first()
		wins = stats.wins if stats is not None else 0
		losses = stats.losses if stats is not None else 0
		online_wins = stats.online_wins if stats is not None else 0
		online_losses = stats.online_losses if stats is not None else 0
		tournament_wins = stats.tournament_wins if stats is not None else 0
		tournament_losses = stats.tournament_losses if stats is not None else 0
		online_matches = online_wins + online_losses
		tournament_matches = tournament_wins + tournament_losses

		return Response(
			{
				"wins": wins,
				"losses": losses,
				"total_matches": wins + losses,
				"online_matches": online_matches,
				"tournament_matches": tournament_matches,
				"progress": {
					"current": wins,
					"target": _next_win_milestone(wins),
				},
				"achievements": _build_achievements(
					request.user.id,
					online_wins=online_wins,
					online_matches=online_matches,
					tournament_matches=tournament_matches,
				),
			}
		)


def _next_win_milestone(wins: int) -> int:
	return max(5, ((wins // 5) + 1) * 5)


def _build_achievements(
	user_id: int,
	*,
	online_wins: int,
	online_matches: int,
	tournament_matches: int,
) -> list[dict[str, object]]:
	from apps.tournaments.models import TournamentEntry

	has_tournament_win = TournamentEntry.objects.filter(
		user_id=user_id,
		status=TournamentEntry.STATUS_WON,
	).exists()

	return [
		{
			"key": "first_match",
			"label": "First Match",
			"description": "Win one online match.",
			"unlocked": online_wins >= 1,
		},
		{
			"key": "tournament_debut",
			"label": "Tournament Debut",
			"description": "Play one tournament match.",
			"unlocked": tournament_matches >= 1,
		},
		{
			"key": "tournament_winner",
			"label": "Tournament Winner",
			"description": "Win one tournament.",
			"unlocked": has_tournament_win,
		},
		{
			"key": "veteran",
			"label": "Veteran",
			"description": "Play 10 online matches.",
			"unlocked": online_matches >= 10,
		},
	]


class GameSettingsSerializer(serializers.Serializer):
	ball_speed = serializers.IntegerField(
		required=False,
		min_value=GAME_SETTINGS_BOUNDS["ball_speed"][0],
		max_value=GAME_SETTINGS_BOUNDS["ball_speed"][1],
	)
	paddle_speed = serializers.IntegerField(
		required=False,
		min_value=GAME_SETTINGS_BOUNDS["paddle_speed"][0],
		max_value=GAME_SETTINGS_BOUNDS["paddle_speed"][1],
	)
	background_color = serializers.RegexField(r"^#[0-9A-Fa-f]{6}$", required=False)
	center_line_color = serializers.RegexField(r"^#[0-9A-Fa-f]{6}$", required=False)
	paddle_color = serializers.RegexField(r"^#[0-9A-Fa-f]{6}$", required=False)
	ball_color = serializers.RegexField(r"^#[0-9A-Fa-f]{6}$", required=False)


class GameSettingsView(APIView):
	permission_classes = [IsAuthenticated]

	def get(self, request):
		return Response(get_user_game_settings(request.user))

	def put(self, request):
		serializer = GameSettingsSerializer(data=request.data, partial=True)
		serializer.is_valid(raise_exception=True)
		settings = save_user_game_settings(request.user, serializer.validated_data)
		return Response(settings)

	def patch(self, request):
		return self.put(request)


# --- HTTP room creation endpoint ---
class CreateRoomView(APIView):
	permission_classes = [IsAuthenticated]

	def post(self, request):
		entry, created = create_room_entry(
			request.user.id,
			get_user_game_settings(request.user),
		)
		expires_in_seconds = OPEN_ROOM_TTL_SECONDS
		if entry.expires_at is not None:
			expires_in_seconds = max(0, int((entry.expires_at - timezone.now()).total_seconds()))
		return Response(
			{
				"room_code": entry.code,
				"status": entry.state,
				"expires_in_seconds": expires_in_seconds,
			},
			status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
		)
