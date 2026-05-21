from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('alertas', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='alertaorm',
            name='fecha_incidente',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='alertaorm',
            name='estado_nna',
            field=models.CharField(blank=True, choices=[('estable', 'Estable'), ('alterado', 'Alterado'), ('riesgo_inminente', 'Riesgo Inminente')], max_length=20, null=True),
        ),
        migrations.AddField(
            model_name='alertaorm',
            name='testigos_evidencias',
            field=models.TextField(blank=True, max_length=2000, null=True),
        ),
        migrations.AddField(
            model_name='alertaorm',
            name='registro_acciones',
            field=models.TextField(blank=True, max_length=2000, null=True),
        ),
    ]
