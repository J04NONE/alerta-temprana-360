from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('alertas', '0002_alertaorm_fecha_incidente_estado_nna'),
    ]

    operations = [
        migrations.AddField(
            model_name='alertaorm',
            name='checklist_sed',
            field=models.JSONField(blank=True, null=True),
        ),
    ]
