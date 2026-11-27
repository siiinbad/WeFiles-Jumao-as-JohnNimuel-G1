import django.db.models.deletion
from django.db import migrations, models


def group_root_uploads(apps, schema_editor):
    files = apps.get_model("vault", "VaultFile").objects.using(schema_editor.connection.alias)
    folders = apps.get_model("vault", "Folder").objects.using(schema_editor.connection.alias)
    owners = list(files.filter(folder__isnull=True).values_list("owner_id", flat=True).distinct())
    for owner_id in owners:
        folder = folders.filter(owner_id=owner_id, parent__isnull=True, name__iexact="Imported files").first()
        if folder is None:
            folder = folders.create(owner_id=owner_id, name="Imported files")
        files.filter(owner_id=owner_id, folder__isnull=True).update(folder_id=folder.pk)


class Migration(migrations.Migration):
    # Commit the backfill before PostgreSQL alters its foreign-key constraints.
    atomic = False
    dependencies = [("vault", "0001_initial")]
    operations = [
        migrations.RunPython(group_root_uploads, migrations.RunPython.noop, atomic=True),
        migrations.AlterField(model_name="vaultfile", name="folder", field=models.ForeignKey(
            on_delete=django.db.models.deletion.RESTRICT, related_name="files", to="vault.folder",
        )),
    ]
