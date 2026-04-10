from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .registry import OPEN_ROOM_TTL_SECONDS, create_room_entry


# --- HTTP room creation endpoint ---
class CreateRoomView(APIView):
	permission_classes = [IsAuthenticated]

	def post(self, request):
		entry, created = create_room_entry(request.user.id)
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
