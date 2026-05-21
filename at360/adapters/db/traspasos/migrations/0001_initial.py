from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name='TraspasoResponsabilidadORM',
            fields=[
                ('id',                  models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('estudiante_id',       models.IntegerField()),
                ('nombre_estudiante',   models.CharField(max_length=200)),
                ('docente_origen_id',   models.IntegerField()),
                ('docente_receptor_id', models.IntegerField()),
                ('estado',              models.CharField(
                    choices=[
                        ('pendiente', 'Pendiente'),
                        ('aceptado',  'Aceptado'),
                        ('rechazado', 'Rechazado'),
                        ('expirado',  'Expirado'),
                    ],
                    default='pendiente',
                    max_length=20,
                )),
                ('creado_en',    models.DateTimeField(auto_now_add=True)),
                ('respondido_en', models.DateTimeField(blank=True, null=True)),
            ],
            options={
                'ordering':   ['-creado_en'],
                'app_label':  'traspasos',
            },
        ),
    ]
