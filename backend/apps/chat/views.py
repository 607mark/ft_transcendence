from django.db import transaction
from django.db.models import Count
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.users.models import User

from .models import ChatMessage, ChatParticipant, ChatThread


MAX_MESSAGE_LENGTH = 280


class MessagesQuerySerializer(serializers.Serializer):
	user_id = serializers.IntegerField(min_value=1)


class MessageCreateSerializer(serializers.Serializer):
	user_id = serializers.IntegerField(min_value=1)
	content = serializers.CharField(max_length=MAX_MESSAGE_LENGTH, trim_whitespace=False)

	def validate_content(self, value):
		if not value.strip():
			raise serializers.ValidationError("Message cannot be empty.")
		return value


class ChatMessageSerializer(serializers.ModelSerializer):
	sender = serializers.SerializerMethodField()
	thread_id = serializers.IntegerField(source="thread.id", read_only=True)

	class Meta:
		model = ChatMessage
		fields = ("id", "thread_id", "sender", "content", "created_at")

	def get_sender(self, obj):
		return {
			"id": obj.sender_id,
			"username": obj.sender.username,
		}


def _find_direct_thread(user_a_id, user_b_id):
	thread_ids = (
		ChatParticipant.objects.filter(
			user_id__in=[user_a_id, user_b_id],
			thread__type=ChatThread.TYPE_DIRECT,
		)
		.values("thread_id")
		.annotate(
			user_count=Count("user_id", distinct=True),
			participant_count=Count("id"),
		)
		.filter(user_count=2, participant_count=2)
		.values_list("thread_id", flat=True)
	)
	return (
		ChatThread.objects.filter(id__in=thread_ids)
		.order_by("id")
		.first()
	)


def _get_or_create_direct_thread(user_a_id, user_b_id):
	with transaction.atomic():
		locked_user_ids = list(
			User.objects.select_for_update()
			.filter(id__in=[user_a_id, user_b_id])
			.order_by("id")
			.values_list("id", flat=True)
		)
		if len(locked_user_ids) != 2:
			return None, False

		thread = _find_direct_thread(user_a_id, user_b_id)
		if thread:
			return thread, False

		thread = ChatThread.objects.create(type=ChatThread.TYPE_DIRECT)
		ChatParticipant.objects.bulk_create(
			[
				ChatParticipant(thread=thread, user_id=user_a_id),
				ChatParticipant(thread=thread, user_id=user_b_id),
			]
		)
		return thread, True


class MessagesView(APIView):
	permission_classes = [IsAuthenticated]

	def get(self, request):
		query = MessagesQuerySerializer(data=request.query_params)
		query.is_valid(raise_exception=True)
		target_user_id = query.validated_data["user_id"]

		if target_user_id == request.user.id:
			return Response({"detail": "Cannot message yourself."}, status=status.HTTP_400_BAD_REQUEST)
		if not User.objects.filter(id=target_user_id).exists():
			return Response({"detail": "User not found."}, status=status.HTTP_404_NOT_FOUND)

		thread = _find_direct_thread(request.user.id, target_user_id)
		if not thread:
			return Response({"thread_id": None, "messages": []})

		messages = (
			ChatMessage.objects.filter(thread=thread)
			.select_related("sender")
			.order_by("created_at", "id")
		)
		return Response(
			{
				"thread_id": thread.id,
				"messages": ChatMessageSerializer(messages, many=True).data,
			}
		)

	def post(self, request):
		serializer = MessageCreateSerializer(data=request.data)
		serializer.is_valid(raise_exception=True)

		target_user_id = serializer.validated_data["user_id"]
		content = serializer.validated_data["content"]

		if target_user_id == request.user.id:
			return Response({"detail": "Cannot message yourself."}, status=status.HTTP_400_BAD_REQUEST)

		thread, _ = _get_or_create_direct_thread(request.user.id, target_user_id)
		if thread is None:
			return Response({"detail": "User not found."}, status=status.HTTP_404_NOT_FOUND)

		message = ChatMessage.objects.create(
			thread=thread,
			sender=request.user,
			content=content,
		)
		message = ChatMessage.objects.select_related("sender", "thread").get(id=message.id)
		return Response(ChatMessageSerializer(message).data, status=status.HTTP_201_CREATED)
