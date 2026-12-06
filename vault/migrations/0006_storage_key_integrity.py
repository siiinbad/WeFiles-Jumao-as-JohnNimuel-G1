from django.db import migrations, models


def check_existing_keys(apps, schema_editor):
    files = apps.get_model("vault", "VaultFile").objects.using(schema_editor.connection.alias)
    blanks = files.filter(blob="").count()
    duplicates = files.values("blob").annotate(total=models.Count("pk")).filter(total__gt=1).count()
    if blanks or duplicates:
        raise RuntimeError(
            f"Cannot enforce unique file storage keys: {blanks} blank keys and "
            f"{duplicates} duplicate key groups. Review existing vault metadata "
            "with the system operator before retrying migrate. "
            "No records or stored objects have been changed."
        )


class Migration(migrations.Migration):
    dependencies = [("vault", "0005_favorite")]

    operations = [
        migrations.RunPython(check_existing_keys, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name="vaultfile",
            constraint=models.UniqueConstraint(fields=["blob"], name="vault_storage_key_unique"),
        ),
        migrations.AddConstraint(
            model_name="vaultfile",
            constraint=models.CheckConstraint(condition=~models.Q(blob=""), name="vault_storage_key_nonempty"),
        ),
    ]
