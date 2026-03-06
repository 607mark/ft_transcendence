from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from rest_framework import serializers, status
from rest_framework.authtoken.models import Token
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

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
