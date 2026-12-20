from django.db import migrations
from django.db.models import Q


def verify_google_accounts(apps, schema_editor):
    """Google-created accounts have an email and no usable password: Google already vouched for it."""
    User = apps.get_model("accounts", "User")
    User.objects.exclude(email="").filter(
        Q(password="") | Q(password__startswith="!")
    ).update(email_verified=True)


class Migration(migrations.Migration):
    dependencies = [("accounts", "0005_user_email_reminders_user_email_verified")]

    operations = [migrations.RunPython(verify_google_accounts, migrations.RunPython.noop)]
