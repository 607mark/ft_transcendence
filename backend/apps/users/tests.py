from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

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
