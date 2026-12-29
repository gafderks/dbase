from contextlib import redirect_stdout
from importlib import import_module
from io import StringIO
from types import SimpleNamespace

from django.apps import apps
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.core.management import call_command
from django.db import connection
from django.test import TestCase

from booking.models import Event
from users.models import Role
from users.tests.factories import RoleFactory, UserFactory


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


class OldPermissionsTest(TestCase):
    def setUp(self):
        self.role = RoleFactory()
        self.user = UserFactory()

    def create_permission(self, codename):
        permission = Permission.objects.create(
            content_type=ContentType.objects.get_for_model(Event), codename=codename
        )
        self.role.permissions.add(permission)
        self.user.user_permissions.add(permission)

    def migrate(self):
        output = StringIO()
        module = import_module("booking.migrations.0040_remove_old_permissions")
        with redirect_stdout(output):
            module.remove_old_permissions(apps, SimpleNamespace(connection=connection))
        return output.getvalue()

    def codenames(self, permissions):
        return list(permissions.values_list("codename", flat=True))

    def test_hidden_events_permission_is_kept(self):
        self.create_permission("can_view_hidden_events")
        self.migrate()
        for permissions in [self.role.permissions, self.user.user_permissions]:
            self.assertEqual(self.codenames(permissions), ["view_hidden_events"])

    def test_unused_permission_gives_no_new_rights(self):
        self.create_permission("can_change_other_groups_bookings")
        output = self.migrate()
        self.assertEqual(self.codenames(self.role.permissions), [])
        self.assertEqual(self.codenames(self.user.user_permissions), [])
        self.assertIn(self.role.name, output)
        self.assertIn(self.user.email, output)

    def test_current_permissions_are_not_changed(self):
        self.role.permissions.set(
            Permission.objects.filter(content_type__app_label="booking")
        )
        before = self.codenames(self.role.permissions)
        self.assertEqual(self.migrate(), "")
        self.assertEqual(self.codenames(self.role.permissions), before)
