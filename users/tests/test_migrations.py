from importlib import import_module
from types import SimpleNamespace

from django.apps import apps
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.core.management import call_command
from django.db import connection
from django.test import TestCase

from users.models import Role


class MigrationsTest(TestCase):
    def test_no_migrations_are_missing(self):
        # Exits with an error if a migration is missing
        call_command("makemigrations", check=True, dry_run=True, verbosity=0)

    def test_role_belongs_to_users(self):
        self.assertEqual(Role._meta.app_label, "users")
        self.assertTrue(
            Permission.objects.filter(
                content_type__app_label="users", codename="change_role"
            ).exists()
        )

    def test_history_of_roles_is_kept(self):
        ContentType.objects.filter(app_label="users", model="role").delete()
        old = ContentType.objects.create(app_label="auth", model="role")
        module = import_module("users.migrations.0008_role")
        module.move_content_type(apps, SimpleNamespace(connection=connection))
        old.refresh_from_db()
        self.assertEqual(old.app_label, "users")
