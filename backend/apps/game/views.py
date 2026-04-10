from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .registry import OPEN_ROOM_TTL_SECONDS, create_room_entry


# --- HTTP room creation endpoint ---
class CreateRoomView(APIView):
	def post(self, request):
		entry, created = create_room_entry(request.user.id)
		return Response(
			{
				"room_code": entry.code,
				"status": entry.state,
				"expires_in_seconds": OPEN_ROOM_TTL_SECONDS,
			},
			status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
		)
