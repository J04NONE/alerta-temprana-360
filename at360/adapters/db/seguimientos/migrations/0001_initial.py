from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='SeguimientoORM',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('alerta_id', models.IntegerField()),
                ('actor_id', models.IntegerField()),
                ('tipo_intervencion', models.CharField(
                    choices=[
                        ('llamada', 'Llamada al acudiente'),
                        ('reunion', 'Reunión'),
                        ('citacion', 'Citación'),
                    ],
                    max_length=20,
                )),
                ('observaciones', models.TextField(max_length=2000)),
                ('timestamp', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'ordering': ['timestamp'],
            },
        ),
    ]
