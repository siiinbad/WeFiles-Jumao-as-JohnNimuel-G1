from django.db import migrations, models
from django.db.models import F
import vault.models


def preserve_known_metadata(apps, schema_editor):
    files = apps.get_model("vault", "VaultFile").objects.using(schema_editor.connection.alias)
    files.update(original_name=F("name"))
    files.filter(content_type="").update(content_type="application/octet-stream")


class Migration(migrations.Migration):
    atomic = False
    dependencies = [("vault", "0002_require_file_folder")]
    operations = [
        migrations.AddField(model_name="vaultfile", name="original_name", field=models.CharField(default="", editable=False, max_length=255, validators=[vault.models.validate_name]), preserve_default=False),
        migrations.RunPython(preserve_known_metadata, migrations.RunPython.noop, atomic=True),
        migrations.AlterField(model_name="vaultfile", name="content_type", field=models.CharField(default="application/octet-stream", max_length=150)),
        migrations.AddConstraint(model_name="vaultfile", constraint=models.CheckConstraint(condition=~models.Q(original_name=""), name="vault_original_name_nonempty")),
        migrations.AddConstraint(model_name="vaultfile", constraint=models.CheckConstraint(condition=~models.Q(content_type=""), name="vault_content_type_nonempty")),
    ]
