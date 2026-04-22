from datetime import timedelta

from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase
from django.utils import timezone

from .models import Profile, User


class AuthAndProfileStaffExposureTests(APITestCase):
	def test_signup_returns_is_staff_flag(self):
		response = self.client.post(
			"/api/v1/auth/signup",
			{
				"username": "alice",
				"email": "alice@example.com",
				"password": "Passw0rd!",
			},
			format="json",
		)

		self.assertEqual(response.status_code, status.HTTP_201_CREATED)
		self.assertEqual(response.data["user"]["is_staff"], False)

	def test_profile_returns_is_staff_flag(self):
		user = User.objects.create_user(
			username="admin_user",
			email="admin@example.com",
			password="Passw0rd!",
			is_staff=True,
		)
		Profile.objects.create(user=user)
		token = Token.objects.create(user=user)

		response = self.client.get(
			"/api/v1/profile/me",
			HTTP_AUTHORIZATION=f"Token {token.key}",
		)

		self.assertEqual(response.status_code, status.HTTP_200_OK)
		self.assertEqual(response.data["is_staff"], True)


class PublicUserProfileTests(APITestCase):
	def test_public_user_profile_returns_expected_fields(self):
		user = User.objects.create_user(
			username="public_user",
			email="public@example.com",
			password="Passw0rd!",
		)
		Profile.objects.create(
			user=user,
			display_name="Public User",
			bio="Visible bio",
		)

		response = self.client.get(f"/api/v1/users/{user.id}")

		self.assertEqual(response.status_code, status.HTTP_200_OK)
		self.assertEqual(response.data["id"], user.id)
		self.assertEqual(response.data["username"], "public_user")
		self.assertEqual(response.data["display_name"], "Public User")
		self.assertEqual(response.data["bio"], "Visible bio")
		self.assertIn("is_online", response.data)
		self.assertIn("last_seen_at", response.data)
		self.assertNotIn("email", response.data)

	def test_public_user_profile_returns_404_for_missing_user(self):
		response = self.client.get("/api/v1/users/999999")

		self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class PresencePingTests(APITestCase):
	def test_presence_ping_updates_last_seen(self):
		user = User.objects.create_user(
			username="presence_user",
			email="presence@example.com",
			password="Passw0rd!",
		)
		profile = Profile.objects.create(user=user, last_seen_at=timezone.now() - timedelta(minutes=10))
		token = Token.objects.create(user=user)

		response = self.client.post(
			"/api/v1/presence/ping",
			HTTP_AUTHORIZATION=f"Token {token.key}",
		)

		self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
		profile.refresh_from_db()
		self.assertGreater(profile.last_seen_at, timezone.now() - timedelta(minutes=1))

	def test_presence_ping_requires_authentication(self):
		response = self.client.post("/api/v1/presence/ping")

		self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
