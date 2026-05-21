from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='AlertaORM',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('modulo', models.CharField(choices=[('MOD-01', 'Abuso y Violencia'), ('MOD-02', 'Accidentalidad Escolar'), ('MOD-03', 'Conducta Suicida'), ('MOD-04', 'Consumo de SPA'), ('MOD-05', 'Maternidad/Paternidad Tempranas'), ('MOD-06', 'Trastornos de Aprendizaje')], max_length=6)),
                ('estado', models.CharField(choices=[('activa', 'Activa'), ('en_seguimiento', 'En Seguimiento'), ('remitida', 'Remitida a Orientacion'), ('cerrada', 'Cerrada')], default='activa', max_length=20)),
                ('nivel_riesgo', models.CharField(choices=[('critico', 'Critico'), ('alto', 'Alto'), ('medio', 'Medio')], max_length=10)),
                ('descripcion', models.TextField(max_length=2000)),
                ('estudiante_id', models.IntegerField()),
                ('docente_id', models.IntegerField()),
                ('timestamp', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'ordering': ['-timestamp'],
            },
        ),
    ]
