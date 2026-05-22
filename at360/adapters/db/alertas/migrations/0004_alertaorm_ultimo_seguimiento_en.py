from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('alertas', '0003_alertaorm_checklist_sed'),
    ]

    operations = [
        migrations.AddField(
            model_name='alertaorm',
            name='ultimo_seguimiento_en',
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
