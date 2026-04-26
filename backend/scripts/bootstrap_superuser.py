import os
import sys
from pathlib import Path

import django


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
django.setup()

from django.contrib.auth import get_user_model  # noqa: E402


def main() -> int:
    username = os.getenv("DJANGO_SUPERUSER_USERNAME", "").strip()
    email = os.getenv("DJANGO_SUPERUSER_EMAIL", "").strip().lower()
    password = os.getenv("DJANGO_SUPERUSER_PASSWORD", "")

    if not username or not email or not password:
        print("bootstrap-superuser: skipped (missing DJANGO_SUPERUSER_* env vars)")
        return 0

    user_model = get_user_model()
    existing_user = user_model.objects.filter(username__iexact=username).first()

    if existing_user is not None:
        changed = False
        if existing_user.email != email:
            if user_model.objects.filter(email__iexact=email).exclude(pk=existing_user.pk).exists():
                print(
                    "bootstrap-superuser: failed, a different user already uses "
                    f"'{email}'. Adjust DJANGO_SUPERUSER_EMAIL or clean the data.",
                    file=sys.stderr,
                )
                return 1
            existing_user.email = email
            changed = True
        if not existing_user.is_staff:
            existing_user.is_staff = True
            changed = True
        if not existing_user.is_superuser:
            existing_user.is_superuser = True
            changed = True

        if changed:
            existing_user.save(update_fields=["email", "is_staff", "is_superuser"])
            print(f"bootstrap-superuser: updated existing admin '{username}'")
        else:
            print(f"bootstrap-superuser: admin '{username}' already exists")
        return 0

    if user_model.objects.filter(email=email).exists():
        print(
            "bootstrap-superuser: failed, a different user already uses "
            f"'{email}'. Adjust DJANGO_SUPERUSER_EMAIL or clean the data.",
            file=sys.stderr,
        )
        return 1

    user_model.objects.create_superuser(
        username=username,
        email=email,
        password=password,
    )
    print(f"bootstrap-superuser: created admin '{username}'")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
