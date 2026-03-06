from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend


class EmailBackend(ModelBackend):
	def authenticate(self, request, email=None, password=None, **kwargs):
		if email is None:
			return None
		if password is None:
			return None

		UserModel = get_user_model()
		try:
			user = UserModel.objects.get(email__iexact=email)
		except (UserModel.DoesNotExist, UserModel.MultipleObjectsReturned):
			return None

		if user.check_password(password) and self.user_can_authenticate(user):
			return user
		return None
