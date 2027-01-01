from django.db import migrations

# Permissions that were renamed in migrations 0028 and 0029. Django creates the
# permissions with the new names, but keeps the ones with the old names.
RENAMED = {
    # The old name was still used for listing events
    "can_view_hidden_events": "view_hidden_events",
}
UNUSED = [
    # These have had no effect since the renaming. They are not replaced by the new
    # permissions, because that would give additional rights to users.
    "can_change_other_groups_bookings",
    "can_view_others_groups_bookings",
    "can_change_privileged_events",
    "can_change_locked_events",
    "change_privileged_events",
    "change_locked_events",
]


def remove_old_permissions(apps, schema_editor):
    Permission = apps.get_model("auth", "Permission")
    permissions = Permission.objects.using(schema_editor.connection.alias)

    for old_name, new_name in RENAMED.items():
        for old in permissions.filter(
            content_type__app_label="booking", codename=old_name
        ):
            new, _ = permissions.get_or_create(
                content_type=old.content_type,
                codename=new_name,
                defaults={"name": old.name},
            )
            new.group_set.add(*old.group_set.all())
            new.user_set.add(*old.user_set.all())
            old.delete()

    for old in permissions.filter(
        content_type__app_label="booking", codename__in=UNUSED
    ):
        roles = [role.name for role in old.group_set.all()]
        users = [user.email for user in old.user_set.all()]
        if roles or users:
            print(
                f"\n    Removed unused permission {old.codename} from"
                f" roles {roles} and users {users}",
                end="",
            )
        old.delete()


class Migration(migrations.Migration):
    dependencies = [
        ("auth", "0012_alter_user_first_name_max_length"),
        ("booking", "0039_limit_rate_currency_to_eur"),
        ("users", "0007_alter_user_options"),
    ]

    operations = [
        migrations.RunPython(remove_old_permissions, migrations.RunPython.noop),
    ]
