import os
import uuid

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models


def avatar_upload_path(instance, filename):
	ext = os.path.splitext(filename)[1].lower()
	if ext not in {".png", ".jpg", ".jpeg", ".webp"}:
		ext = ".png"
	return f"avatars/user_{instance.user_id}/{uuid.uuid4().hex}{ext}"


class User(AbstractUser):
	email = models.EmailField(unique=True)

	class Meta:
		db_table = "users"


class Profile(models.Model):
	user = models.OneToOneField(
		settings.AUTH_USER_MODEL,
		on_delete=models.CASCADE,
		related_name="profile",
	)
	display_name = models.CharField(max_length=64, blank=True, null=True)
	bio = models.TextField(blank=True, null=True)
	avatar_url = models.ImageField(
		upload_to=avatar_upload_path,
		max_length=255,
		blank=True,
		null=True,
	)
	last_seen_at = models.DateTimeField(null=True, blank=True)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	class Meta:
		db_table = "profiles"

	def __str__(self) -> str:
		return f"Profile({self.user_id})"


class Friendship(models.Model):
	STATUS_PENDING = "pending"
	STATUS_ACCEPTED = "accepted"
	STATUS_REJECTED = "rejected"
	STATUS_CHOICES = [
		(STATUS_PENDING, "Pending"),
		(STATUS_ACCEPTED, "Accepted"),
		(STATUS_REJECTED, "Rejected"),
	]

	sender = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		on_delete=models.CASCADE,
		related_name="friendships_sent",
	)
	receiver = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		on_delete=models.CASCADE,
		related_name="friendships_received",
	)
	status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	class Meta:
		db_table = "friendships"
		constraints = [
			models.UniqueConstraint(
				fields=["sender", "receiver"],
				name="uniq_friendship_sender_receiver",
			),
		]

	def __str__(self) -> str:
		return f"Friendship({self.sender_id}->{self.receiver_id})"
