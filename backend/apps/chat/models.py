from django.conf import settings
from django.db import models


class ChatThread(models.Model):
	TYPE_DIRECT = "direct"
	TYPE_GROUP = "group"
	TYPE_CHOICES = [
		(TYPE_DIRECT, "Direct"),
		(TYPE_GROUP, "Group"),
	]

	type = models.CharField(max_length=16, choices=TYPE_CHOICES, default=TYPE_DIRECT)
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		db_table = "chat_threads"

	def __str__(self) -> str:
		return f"ChatThread({self.id}, {self.type})"


class ChatParticipant(models.Model):
	thread = models.ForeignKey(
		ChatThread,
		on_delete=models.CASCADE,
		related_name="participants",
	)
	user = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		on_delete=models.CASCADE,
		related_name="chat_participations",
	)

	class Meta:
		db_table = "chat_participants"
		constraints = [
			models.UniqueConstraint(
				fields=["thread", "user"],
				name="uniq_chat_participant",
			),
		]

	def __str__(self) -> str:
		return f"ChatParticipant({self.thread_id}, {self.user_id})"


class ChatMessage(models.Model):
	thread = models.ForeignKey(
		ChatThread,
		on_delete=models.CASCADE,
		related_name="messages",
	)
	sender = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		on_delete=models.CASCADE,
		related_name="chat_messages_sent",
	)
	content = models.TextField()
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		db_table = "chat_messages"

	def __str__(self) -> str:
		return f"ChatMessage({self.thread_id}, {self.sender_id})"
