from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .registry import OPEN_ROOM_TTL_SECONDS, create_room_entry
from .services import get_user_game_settings, save_user_game_settings


class GameSettingsSerializer(serializers.Serializer):
	ball_speed = serializers.IntegerField(required=False, min_value=150, max_value=600)
	paddle_speed = serializers.IntegerField(required=False, min_value=200, max_value=800)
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
