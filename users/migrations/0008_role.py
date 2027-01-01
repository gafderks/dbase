import django.contrib.auth.models
from django.db import migrations


def move_content_type(apps, schema_editor):
    """
    The role model used to be in the auth app. Keeps the history of the roles in the
    admin and any permissions for managing roles.
    """
    ContentType = apps.get_model("contenttypes", "ContentType")
    content_types = ContentType.objects.using(schema_editor.connection.alias)
    if not content_types.filter(app_label="users", model="role").exists():
        content_types.filter(app_label="auth", model="role").update(app_label="users")


class Migration(migrations.Migration):
    dependencies = [
        ("auth", "0012_alter_user_first_name_max_length"),
        ("contenttypes", "0002_remove_content_type_name"),
        ("users", "0007_alter_user_options"),
    ]

    operations = [
        migrations.CreateModel(
            name="Role",
            fields=[],
            options={
                "verbose_name": "role",
                "verbose_name_plural": "roles",
                "proxy": True,
                "indexes": [],
                "constraints": [],
            },
            bases=("auth.group",),
            managers=[
                ("objects", django.contrib.auth.models.GroupManager()),
            ],
        ),
        migrations.RunPython(move_content_type, migrations.RunPython.noop),
    ]
