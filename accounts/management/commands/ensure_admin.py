import os
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from accounts.models import UserProfile


class Command(BaseCommand):
    help = "Creates or updates initial Admin (and optional Staff) user from environment variables."

    def handle(self, *args, **options):
        admin_username = os.getenv("ADMIN_USERNAME", "admin").strip() or "admin"
        admin_email = os.getenv("ADMIN_EMAIL", "admin@apexinventory.com").strip()
        admin_password = os.getenv("ADMIN_PASSWORD") or os.getenv("DJANGO_SUPERUSER_PASSWORD")

        if admin_password:
            admin_user, created = User.objects.get_or_create(
                username=admin_username,
                defaults={
                    "email": admin_email,
                    "first_name": "Aditya",
                    "last_name": "Sharma",
                    "is_staff": True,
                    "is_superuser": True,
                    "is_active": True,
                },
            )
            admin_user.is_staff = True
            admin_user.is_superuser = True
            admin_user.is_active = True
            if admin_email and not admin_user.email:
                admin_user.email = admin_email
            admin_user.set_password(admin_password)
            admin_user.save()

            profile, _ = UserProfile.objects.get_or_create(user=admin_user)
            profile.role = UserProfile.ROLE_ADMIN
            profile.save()

            action = "Created" if created else "Updated"
            self.stdout.write(self.style.SUCCESS(f"✓ {action} admin user '{admin_username}' from environment variable."))
        else:
            self.stdout.write(self.style.WARNING("ADMIN_PASSWORD not set; skipping admin sync."))

        staff_username = os.getenv("STAFF_USERNAME", "staff").strip() or "staff"
        staff_email = os.getenv("STAFF_EMAIL", "divya@apexinventory.com").strip()
        staff_password = os.getenv("STAFF_PASSWORD")

        if staff_password:
            staff_user, created = User.objects.get_or_create(
                username=staff_username,
                defaults={
                    "email": staff_email,
                    "first_name": "Divya",
                    "last_name": "Patel",
                    "is_staff": True,
                    "is_superuser": False,
                    "is_active": True,
                },
            )
            staff_user.is_staff = True
            staff_user.is_active = True
            if staff_email and not staff_user.email:
                staff_user.email = staff_email
            staff_user.set_password(staff_password)
            staff_user.save()

            profile, _ = UserProfile.objects.get_or_create(user=staff_user)
            profile.role = UserProfile.ROLE_STAFF
            profile.save()

            action = "Created" if created else "Updated"
            self.stdout.write(self.style.SUCCESS(f"✓ {action} staff user '{staff_username}' from environment variable."))
