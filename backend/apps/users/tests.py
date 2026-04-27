from datetime import timedelta
from io import BytesIO
import tempfile

from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase
from django.utils import timezone
from PIL import Image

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


class ProfileUpdateValidationTests(APITestCase):
	def setUp(self):
		self.user = User.objects.create_user(
			username="profile_user",
			email="profile_user@example.com",
			password="Passw0rd!",
		)
		Profile.objects.create(user=self.user, display_name="Original")
		self.token = Token.objects.create(user=self.user)
		self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")

	def test_patch_rejects_bio_over_2000_characters(self):
		response = self.client.patch(
			"/api/v1/profile/me",
			{"bio": "a" * 2001},
			format="json",
		)

		self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
		self.assertIn("bio", response.data)

	def test_patch_whitespace_only_display_name_clears_field(self):
		response = self.client.patch(
			"/api/v1/profile/me",
			{"display_name": "   "},
			format="json",
		)

		self.assertEqual(response.status_code, status.HTTP_200_OK)
		self.user.profile.refresh_from_db()
		self.assertIsNone(self.user.profile.display_name)
		self.assertIsNone(response.data["profile"]["display_name"])

	def test_patch_uploads_avatar(self):
		with tempfile.TemporaryDirectory() as media_root, self.settings(MEDIA_ROOT=media_root):
			image = BytesIO()
			Image.new("RGB", (32, 32), color="white").save(image, format="PNG")
			image.seek(0)
			image.name = "avatar.png"

			response = self.client.patch(
				"/api/v1/profile/me",
				{"avatar": image},
				format="multipart",
			)

			self.assertEqual(response.status_code, status.HTTP_200_OK)
			self.user.profile.refresh_from_db()
			self.assertTrue(self.user.profile.avatar_url.name.startswith(f"avatars/user_{self.user.id}/"))
			self.assertTrue(self.user.profile.avatar_url.name.endswith(".png"))
			self.assertTrue(response.data["profile"]["avatar_url"].endswith(".png"))

	def test_patch_removes_avatar(self):
		with tempfile.TemporaryDirectory() as media_root, self.settings(MEDIA_ROOT=media_root):
			image = BytesIO()
			Image.new("RGB", (32, 32), color="white").save(image, format="PNG")
			image.seek(0)
			image.name = "avatar.png"
			self.user.profile.avatar_url.save("avatar.png", image)

			response = self.client.patch(
				"/api/v1/profile/me",
				{"avatar": None},
				format="json",
			)

			self.assertEqual(response.status_code, status.HTTP_200_OK)
			self.user.profile.refresh_from_db()
			self.assertFalse(self.user.profile.avatar_url)
			self.assertIsNone(response.data["profile"]["avatar_url"])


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
		self.assertIsNone(response.data["is_online"])
		self.assertIsNone(response.data["last_seen_at"])
		self.assertNotIn("email", response.data)

	def test_authenticated_public_user_profile_includes_presence(self):
		user = User.objects.create_user(
			username="presence_target",
			email="presence_target@example.com",
			password="Passw0rd!",
		)
		Profile.objects.create(
			user=user,
			display_name="Presence Target",
			last_seen_at=timezone.now(),
		)

		requester = User.objects.create_user(
			username="viewer",
			email="viewer@example.com",
			password="Passw0rd!",
		)
		token = Token.objects.create(user=requester)

		response = self.client.get(
			f"/api/v1/users/{user.id}",
			HTTP_AUTHORIZATION=f"Token {token.key}",
		)

		self.assertEqual(response.status_code, status.HTTP_200_OK)
		self.assertIsNotNone(response.data["last_seen_at"])
		self.assertTrue(response.data["is_online"])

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


class UserSearchTests(APITestCase):
	def test_user_search_requires_authentication(self):
		response = self.client.get("/api/v1/users/search?q=ali")

		self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

	def test_user_search_matches_username_and_display_name_and_excludes_self(self):
		requester = User.objects.create_user(
			username="alice",
			email="alice@example.com",
			password="Passw0rd!",
		)
		Profile.objects.create(user=requester, display_name="Alice Self")
		token = Token.objects.create(user=requester)

		username_match = User.objects.create_user(
			username="alicia",
			email="alicia@example.com",
			password="Passw0rd!",
		)
		Profile.objects.create(user=username_match, display_name="Different Name")

		display_name_match = User.objects.create_user(
			username="bob",
			email="bob@example.com",
			password="Passw0rd!",
		)
		Profile.objects.create(user=display_name_match, display_name="Alice Bob")

		non_match = User.objects.create_user(
			username="charlie",
			email="charlie@example.com",
			password="Passw0rd!",
		)
		Profile.objects.create(user=non_match, display_name="Charlie")

		response = self.client.get(
			"/api/v1/users/search?q=ali",
			HTTP_AUTHORIZATION=f"Token {token.key}",
		)

		self.assertEqual(response.status_code, status.HTTP_200_OK)
		self.assertEqual([item["id"] for item in response.data], [username_match.id, display_name_match.id])
		self.assertNotIn(requester.id, [item["id"] for item in response.data])
		self.assertNotIn(non_match.id, [item["id"] for item in response.data])

	def test_user_search_honors_limit(self):
		requester = User.objects.create_user(
			username="searcher",
			email="searcher@example.com",
			password="Passw0rd!",
		)
		Profile.objects.create(user=requester)
		token = Token.objects.create(user=requester)

		for index in range(3):
			user = User.objects.create_user(
				username=f"match{index}",
				email=f"match{index}@example.com",
				password="Passw0rd!",
			)
			Profile.objects.create(user=user, display_name=f"Match {index}")

		response = self.client.get(
			"/api/v1/users/search?q=match&limit=2",
			HTTP_AUTHORIZATION=f"Token {token.key}",
		)

		self.assertEqual(response.status_code, status.HTTP_200_OK)
		self.assertEqual(len(response.data), 2)

	def test_user_search_keeps_username_matches_without_profile(self):
		requester = User.objects.create_user(
			username="lookup",
			email="lookup@example.com",
			password="Passw0rd!",
		)
		Profile.objects.create(user=requester)
		token = Token.objects.create(user=requester)

		user_without_profile = User.objects.create_user(
			username="lookuptarget",
			email="lookuptarget@example.com",
			password="Passw0rd!",
		)

		response = self.client.get(
			"/api/v1/users/search?q=lookup",
			HTTP_AUTHORIZATION=f"Token {token.key}",
		)

		self.assertEqual(response.status_code, status.HTTP_200_OK)
		self.assertIn(user_without_profile.id, [item["id"] for item in response.data])

	def test_user_search_rejects_blank_query(self):
		requester = User.objects.create_user(
			username="blanktester",
			email="blanktester@example.com",
			password="Passw0rd!",
		)
		Profile.objects.create(user=requester)
		token = Token.objects.create(user=requester)

		response = self.client.get(
			"/api/v1/users/search?q=   ",
			HTTP_AUTHORIZATION=f"Token {token.key}",
		)

		self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
