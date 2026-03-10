from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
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

from .models import Profile, User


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
				"user": {"id": user.id, "username": user.username, "email": user.email},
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
				"user": {"id": user.id, "username": user.username, "email": user.email},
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
				"profile": serializer.data,
			}
		)
