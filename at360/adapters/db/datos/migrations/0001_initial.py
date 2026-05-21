from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name='DatoAcademicoORM',
            fields=[
                ('id',             models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('estudiante_id',  models.IntegerField()),
                ('nombre',         models.CharField(max_length=200)),
                ('asignatura',     models.CharField(max_length=200)),
                ('nota',           models.FloatField()),
                ('num_matriculas', models.IntegerField(default=1)),
                ('docente_id',     models.IntegerField()),
                ('cargado_en',     models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'ordering': ['-cargado_en'],
            },
        ),
    ]
