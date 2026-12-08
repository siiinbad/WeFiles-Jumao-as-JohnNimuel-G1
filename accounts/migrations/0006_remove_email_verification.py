from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0005_user_avatar_icon_user_display_name_and_more"),
    ]

    # Keep the current contact email, approval state and password hash. An
    # unconfirmed pending address never replaced the account's contact email.
    operations = [
        migrations.RemoveField(model_name="user", name="email_verification_required"),
        migrations.RemoveField(model_name="user", name="email_verified_at"),
        migrations.RemoveField(model_name="user", name="pending_email"),
    ]
