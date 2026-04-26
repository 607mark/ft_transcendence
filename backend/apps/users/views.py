from datetime import timedelta

from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.authtoken.models import Token
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView
from PIL import Image, UnidentifiedImageError
from PIL.Image import DecompressionBombError

from .models import Friendship, Profile, User


class SignupSerializer(serializers.Serializer):
	username = serializers.CharField(max_length=150)
	email = serializers.EmailField(max_length=254)
	password = serializers.CharField(min_length=8, write_only=True)

	def validate_username(self, value):
		username = value.strip()
		if User.objects.filter(username__iexact=username).exists():
			raise serializers.ValidationError("Username already in use")
		return username

	def validate_email(self, value):
		email = value.strip().lower()
		if User.objects.filter(email__iexact=email).exists():
			raise serializers.ValidationError("Email already in use")
		return email

	def validate_password(self, value):
		try:
			validate_password(value)
		except DjangoValidationError as exc:
			raise serializers.ValidationError(exc.messages)
		return value


class LoginSerializer(serializers.Serializer):
	email = serializers.EmailField(max_length=254)
	password = serializers.CharField(write_only=True, style={"input_type": "password"})

	def validate_email(self, value):
		return value.strip().lower()


class SignupView(APIView):
	permission_classes = [AllowAny]

	def post(self, request):
		serializer = SignupSerializer(data=request.data)
		serializer.is_valid(raise_exception=True)

		username = serializer.validated_data["username"]
		email = serializer.validated_data["email"]
		password = serializer.validated_data["password"]

		try:
			with transaction.atomic():
				user = User.objects.create_user(username=username, email=email, password=password)
				Profile.objects.create(user=user)
				token, _ = Token.objects.get_or_create(user=user)
		except IntegrityError:
			raise serializers.ValidationError({"detail": "Username or email already exists"})

		return Response(
			{
				"token": token.key,
				"user": {
					"id": user.id,
					"username": user.username,
					"email": user.email,
					"is_staff": user.is_staff,
				},
			},
			status=status.HTTP_201_CREATED,
		)


class LoginView(APIView):
	permission_classes = [AllowAny]
	throttle_classes = [AnonRateThrottle]

	def post(self, request):
		serializer = LoginSerializer(data=request.data)
		serializer.is_valid(raise_exception=True)

		email = serializer.validated_data["email"]
		password = serializer.validated_data["password"]

		user = authenticate(request, email=email, password=password)
		if user is None:
			raise AuthenticationFailed("Invalid credentials")

		token, _ = Token.objects.get_or_create(user=user)
		return Response(
			{
				"token": token.key,
				"user": {
					"id": user.id,
					"username": user.username,
					"email": user.email,
					"is_staff": user.is_staff,
				},
			}
		)


class LogoutView(APIView):
	permission_classes = [IsAuthenticated]

	def post(self, request):
		if request.auth:
			request.auth.delete()
		else:
			Token.objects.filter(user=request.user).delete()
		return Response(status=status.HTTP_204_NO_CONTENT)


class ProfileSerializer(serializers.ModelSerializer):
	avatar = serializers.ImageField(source="avatar_url", required=False, allow_null=True, write_only=True)
	avatar_url = serializers.ImageField(read_only=True)

	class Meta:
		model = Profile
		fields = ("display_name", "bio", "avatar", "avatar_url", "last_seen_at")
		read_only_fields = ("avatar_url", "last_seen_at")

	def validate_display_name(self, value):
		if value is None:
			return value

		value = value.strip()
		return value or None

	def validate_bio(self, value):
		if value is None:
			return value
		if len(value) > 2000:
			raise serializers.ValidationError("Bio must be 2000 characters or less.")
		return value

	def validate_avatar(self, value):
		if value is None:
			return value

		if value.size > 2 * 1024 * 1024:
			raise serializers.ValidationError("Avatar must be 2MB or smaller.")

		try:
			with Image.open(value) as image:
				image.verify()
				format_name = (image.format or "").upper()
			value.seek(0)
			with Image.open(value) as image:
				width, height = image.size
		except (UnidentifiedImageError, DecompressionBombError, OSError, ValueError) as exc:
			raise serializers.ValidationError("Avatar file is not a valid image.") from exc
		finally:
			value.seek(0)

		allowed_formats = {"PNG": ".png", "JPEG": ".jpg", "WEBP": ".webp"}
		ext = allowed_formats.get(format_name)
		if not ext:
			raise serializers.ValidationError("Avatar must be PNG, JPG, or WEBP.")

		if width > 1024 or height > 1024:
			raise serializers.ValidationError("Avatar must be at most 1024x1024.")

		value.name = f"avatar{ext}"
		return value

	def update(self, instance, validated_data):
		avatar_provided = "avatar_url" in validated_data
		new_avatar = validated_data.pop("avatar_url", None)
		old_avatar = instance.avatar_url

		for attr, value in validated_data.items():
			setattr(instance, attr, value)

		if avatar_provided:
			if new_avatar is None:
				instance.avatar_url = None
			else:
				instance.avatar_url = new_avatar

		instance.save()

		if avatar_provided and old_avatar:
			new_name = instance.avatar_url.name if instance.avatar_url else None
			if new_name is None or old_avatar.name != new_name:
				transaction.on_commit(lambda: old_avatar.delete(save=False))

		return instance


class ProfileView(APIView):
	permission_classes = [IsAuthenticated]
	parser_classes = [MultiPartParser, FormParser, JSONParser]

	def get(self, request):
		profile, _ = Profile.objects.get_or_create(user=request.user)
		serializer = ProfileSerializer(profile, context={"request": request})
		return Response(
			{
				"id": request.user.id,
				"username": request.user.username,
				"email": request.user.email,
				"is_staff": request.user.is_staff,
				"profile": serializer.data,
			}
		)

	def patch(self, request):
		profile, _ = Profile.objects.get_or_create(user=request.user)
		serializer = ProfileSerializer(profile, data=request.data, partial=True, context={"request": request})
		serializer.is_valid(raise_exception=True)
		serializer.save()
		return Response(
			{
				"id": request.user.id,
				"username": request.user.username,
				"email": request.user.email,
				"is_staff": request.user.is_staff,
				"profile": serializer.data,
			}
		)


class PresencePingView(APIView):
	permission_classes = [IsAuthenticated]

	def post(self, request):
		now = timezone.now()
		_touch_last_seen(request.user, now)
		return Response(status=status.HTTP_204_NO_CONTENT)


class UserPublicProfileView(APIView):
	permission_classes = [AllowAny]

	def get(self, request, user_id):
		user = User.objects.filter(id=user_id).select_related("profile").first()
		if user is None:
			return Response({"detail": "User not found."}, status=status.HTTP_404_NOT_FOUND)

		now = timezone.now()
		profile = _get_profile_or_none(user)
		return Response(_user_payload(user, profile, now, request))


class UserSearchQuerySerializer(serializers.Serializer):
	q = serializers.CharField(max_length=150)
	limit = serializers.IntegerField(required=False, min_value=1, max_value=20, default=10)

	def validate_q(self, value):
		query = value.strip()
		if not query:
			raise serializers.ValidationError("Search query cannot be empty.")
		return query


class UserSearchView(APIView):
	permission_classes = [IsAuthenticated]

	def get(self, request):
		serializer = UserSearchQuerySerializer(data=request.query_params)
		serializer.is_valid(raise_exception=True)

		query = serializer.validated_data["q"]
		limit = serializer.validated_data["limit"]
		now = timezone.now()
		username_match_ids = User.objects.filter(username__icontains=query).values_list("id", flat=True)
		profile_match_ids = Profile.objects.filter(display_name__icontains=query).values_list("user_id", flat=True)

		users = (
			User.objects.select_related("profile")
			.filter(Q(id__in=username_match_ids) | Q(id__in=profile_match_ids))
			.exclude(id=request.user.id)
			.order_by("username")
			[:limit]
		)

		return Response([_user_payload(user, _get_profile_or_none(user), now, request) for user in users])


class FriendActionSerializer(serializers.Serializer):
	ACTION_REQUEST = "request"
	ACTION_ACCEPT = "accept"
	ACTION_REJECT = "reject"
	ACTION_CANCEL = "cancel"
	ACTION_REMOVE = "remove"
	ACTION_CHOICES = [
		(ACTION_REQUEST, "Request"),
		(ACTION_ACCEPT, "Accept"),
		(ACTION_REJECT, "Reject"),
		(ACTION_CANCEL, "Cancel"),
		(ACTION_REMOVE, "Remove"),
	]

	action = serializers.ChoiceField(choices=ACTION_CHOICES)
	user_id = serializers.IntegerField(required=False, min_value=1)
	username = serializers.CharField(required=False, allow_blank=False, max_length=150)

	def validate_username(self, value):
		username = value.strip()
		if not username:
			raise serializers.ValidationError("Username cannot be empty.")
		return username

	def validate(self, attrs):
		has_user_id = attrs.get("user_id") is not None
		has_username = bool(attrs.get("username"))
		if has_user_id == has_username:
			raise serializers.ValidationError("Provide exactly one of user_id or username.")
		return attrs


ONLINE_WINDOW = timedelta(minutes=5)
LAST_SEEN_UPDATE_INTERVAL = timedelta(seconds=60)


def _touch_last_seen(user, now):
	profile, created = Profile.objects.get_or_create(
		user=user,
		defaults={"last_seen_at": now},
	)
	if created:
		return

	last_seen_at = profile.last_seen_at
	if last_seen_at is None or last_seen_at <= now - LAST_SEEN_UPDATE_INTERVAL:
		profile.last_seen_at = now
		profile.save(update_fields=["last_seen_at"])


def _resolve_target_user(validated_data):
	user_id = validated_data.get("user_id")
	if user_id is not None:
		return User.objects.filter(id=user_id).first()
	return User.objects.filter(username__iexact=validated_data["username"]).first()


def _get_profile_or_none(user):
	try:
		return user.profile
	except Profile.DoesNotExist:
		return None


def _load_friendship_pair(actor_id, target_id, lock=False):
	friendships = Friendship.objects.filter(
		Q(sender_id=actor_id, receiver_id=target_id)
		| Q(sender_id=target_id, receiver_id=actor_id)
	)
	if lock:
		friendships = friendships.select_for_update()

	outgoing = None
	incoming = None
	for friendship in friendships:
		if friendship.sender_id == actor_id:
			outgoing = friendship
		else:
			incoming = friendship
	return outgoing, incoming


def _pair_has_status(outgoing, incoming, status):
	return (
		(outgoing is not None and outgoing.status == status)
		or (incoming is not None and incoming.status == status)
	)


def _user_payload(user, profile, now, request=None):
	last_seen_at = profile.last_seen_at if profile else None
	is_online = bool(last_seen_at and last_seen_at >= now - ONLINE_WINDOW)
	avatar_url = None
	include_presence = bool(request is not None and getattr(request.user, "is_authenticated", False))
	if profile and profile.avatar_url:
		raw_url = profile.avatar_url.url
		avatar_url = request.build_absolute_uri(raw_url) if request is not None else raw_url
	return {
		"id": user.id,
		"username": user.username,
		"display_name": profile.display_name if profile else None,
		"bio": profile.bio if profile else None,
		"avatar_url": avatar_url,
		"last_seen_at": last_seen_at if include_presence else None,
		"is_online": is_online if include_presence else None,
	}


class FriendsView(APIView):
	permission_classes = [IsAuthenticated]

	def _handle_request_action(self, actor_id, target_id, outgoing, incoming):
		if _pair_has_status(outgoing, incoming, Friendship.STATUS_ACCEPTED):
			return Response({"detail": "Already friends."}, status=status.HTTP_400_BAD_REQUEST)

		if outgoing and outgoing.status == Friendship.STATUS_PENDING:
			return Response({"detail": "Request already sent."}, status=status.HTTP_400_BAD_REQUEST)

		if incoming and incoming.status == Friendship.STATUS_PENDING:
			incoming.status = Friendship.STATUS_ACCEPTED
			incoming.save(update_fields=["status"])
			if outgoing:
				outgoing.delete()
			return Response({"status": "accepted"})

		if outgoing:
			outgoing.status = Friendship.STATUS_PENDING
			outgoing.save(update_fields=["status"])
			if incoming:
				incoming.delete()
			return Response({"status": "pending"})

		# Incoming row can only be rejected at this point; replace it with a new outgoing request.
		if incoming:
			incoming.delete()

		try:
			Friendship.objects.create(
				sender_id=actor_id,
				receiver_id=target_id,
				status=Friendship.STATUS_PENDING,
			)
		except IntegrityError:
			return Response({"detail": "Request already exists."}, status=status.HTTP_400_BAD_REQUEST)
		return Response({"status": "pending"}, status=status.HTTP_201_CREATED)

	def _handle_accept_action(self, outgoing, incoming):
		if incoming and incoming.status == Friendship.STATUS_PENDING:
			incoming.status = Friendship.STATUS_ACCEPTED
			incoming.save(update_fields=["status"])
			if outgoing and outgoing.status != Friendship.STATUS_ACCEPTED:
				outgoing.delete()
			return Response({"status": "accepted"})

		if _pair_has_status(outgoing, incoming, Friendship.STATUS_ACCEPTED):
			return Response({"detail": "Already friends."}, status=status.HTTP_400_BAD_REQUEST)

		return Response({"detail": "No pending request to accept."}, status=status.HTTP_400_BAD_REQUEST)

	def _handle_reject_action(self, outgoing, incoming):
		if not incoming or incoming.status != Friendship.STATUS_PENDING:
			return Response({"detail": "No pending request to reject."}, status=status.HTTP_400_BAD_REQUEST)

		incoming.status = Friendship.STATUS_REJECTED
		incoming.save(update_fields=["status"])
		if outgoing and outgoing.status == Friendship.STATUS_PENDING:
			outgoing.delete()
		return Response({"status": "rejected"})

	def _handle_cancel_action(self, outgoing, incoming):
		if not outgoing or outgoing.status != Friendship.STATUS_PENDING:
			return Response({"detail": "No outgoing request to cancel."}, status=status.HTTP_400_BAD_REQUEST)

		outgoing.delete()
		if incoming and incoming.status == Friendship.STATUS_PENDING:
			incoming.delete()
		return Response(status=status.HTTP_204_NO_CONTENT)

	def _handle_remove_action(self, outgoing, incoming):
		deleted = False
		for friendship in (outgoing, incoming):
			if friendship and friendship.status == Friendship.STATUS_ACCEPTED:
				friendship.delete()
				deleted = True

		if deleted:
			return Response(status=status.HTTP_204_NO_CONTENT)
		return Response({"detail": "Not friends."}, status=status.HTTP_400_BAD_REQUEST)

	def get(self, request):
		now = timezone.now()
		_touch_last_seen(request.user, now)

		friendships = (
			Friendship.objects.filter(
				Q(sender=request.user) | Q(receiver=request.user),
				status__in=[Friendship.STATUS_PENDING, Friendship.STATUS_ACCEPTED],
			)
			.select_related(
				"sender",
				"receiver",
				"sender__profile",
				"receiver__profile",
			)
			.order_by("created_at")
		)

		friends = {}
		incoming = {}
		outgoing = {}

		for friendship in friendships:
			if friendship.sender_id == request.user.id:
				other_user = friendship.receiver
				other_profile = _get_profile_or_none(friendship.receiver)
				if friendship.status == Friendship.STATUS_PENDING:
					outgoing.setdefault(other_user.id, _user_payload(other_user, other_profile, now, request))
				elif friendship.status == Friendship.STATUS_ACCEPTED:
					friends.setdefault(other_user.id, _user_payload(other_user, other_profile, now, request))
			else:
				other_user = friendship.sender
				other_profile = _get_profile_or_none(friendship.sender)
				if friendship.status == Friendship.STATUS_PENDING:
					incoming.setdefault(other_user.id, _user_payload(other_user, other_profile, now, request))
				elif friendship.status == Friendship.STATUS_ACCEPTED:
					friends.setdefault(other_user.id, _user_payload(other_user, other_profile, now, request))

		return Response(
			{
				"friends": list(friends.values()),
				"incoming": list(incoming.values()),
				"outgoing": list(outgoing.values()),
			}
		)

	def post(self, request):
		serializer = FriendActionSerializer(data=request.data)
		serializer.is_valid(raise_exception=True)
		action = serializer.validated_data["action"]

		target_user = _resolve_target_user(serializer.validated_data)

		if target_user is None:
			return Response({"detail": "User not found."}, status=status.HTTP_404_NOT_FOUND)
		if target_user.id == request.user.id:
			return Response({"detail": "Cannot target yourself."}, status=status.HTTP_400_BAD_REQUEST)

		now = timezone.now()
		_touch_last_seen(request.user, now)

		with transaction.atomic():
			# Lock both users in a stable order so concurrent actions for the same pair serialize.
			locked_user_ids = list(
				User.objects.select_for_update()
				.filter(id__in=[request.user.id, target_user.id])
				.order_by("id")
				.values_list("id", flat=True)
			)
			if len(locked_user_ids) != 2:
				return Response({"detail": "User not found."}, status=status.HTTP_404_NOT_FOUND)

			outgoing, incoming = _load_friendship_pair(request.user.id, target_user.id, lock=True)

			if action == FriendActionSerializer.ACTION_REQUEST:
				return self._handle_request_action(request.user.id, target_user.id, outgoing, incoming)

			if action == FriendActionSerializer.ACTION_ACCEPT:
				return self._handle_accept_action(outgoing, incoming)

			if action == FriendActionSerializer.ACTION_REJECT:
				return self._handle_reject_action(outgoing, incoming)

			if action == FriendActionSerializer.ACTION_CANCEL:
				return self._handle_cancel_action(outgoing, incoming)

			if action == FriendActionSerializer.ACTION_REMOVE:
				return self._handle_remove_action(outgoing, incoming)

		return Response({"detail": "Unsupported action."}, status=status.HTTP_400_BAD_REQUEST)
