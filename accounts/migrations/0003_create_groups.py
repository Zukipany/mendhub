from django.contrib.auth.management import create_permissions
from django.db import migrations

GROUPS = {
    # Organisers run cafés and events and can see who booked in.
    'Organisers': [
        ('events', 'add_repaircafe'), ('events', 'change_repaircafe'), ('events', 'delete_repaircafe'),
        ('events', 'add_repairevent'), ('events', 'change_repairevent'), ('events', 'delete_repairevent'),
        ('repairs', 'view_booking'),
    ],
    # Fixers volunteer at events and log the repairs they do.
    'Fixers': [
        ('repairs', 'view_item'), ('repairs', 'view_booking'),
        ('repairs', 'add_repairlog'), ('repairs', 'change_repairlog'),
    ],
}


def create_groups(apps, schema_editor):
    # Permissions are normally created after all migrations (post_migrate), so create them now.
    for app_config in apps.get_app_configs():
        app_config.models_module = True
        create_permissions(app_config, apps=apps, verbosity=0)
        app_config.models_module = None

    Group = apps.get_model('auth', 'Group')
    Permission = apps.get_model('auth', 'Permission')
    for name, perms in GROUPS.items():
        group, _ = Group.objects.get_or_create(name=name)
        for app_label, codename in perms:
            group.permissions.add(Permission.objects.get(content_type__app_label=app_label, codename=codename))


def delete_groups(apps, schema_editor):
    apps.get_model('auth', 'Group').objects.filter(name__in=GROUPS).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('accounts', '0002_profile_skills'),
        ('auth', '0012_alter_user_first_name_max_length'),
        ('contenttypes', '0002_remove_content_type_name'),
        ('events', '0001_initial'),
        ('repairs', '0001_initial'),
    ]

    operations = [migrations.RunPython(create_groups, delete_groups)]
