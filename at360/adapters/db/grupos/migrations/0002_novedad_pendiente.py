from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('grupos', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='grupoasignacionorm',
            name='novedad_pendiente',
            field=models.BooleanField(default=False),
        ),
    ]
