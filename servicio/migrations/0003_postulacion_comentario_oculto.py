from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('servicio', '0002_postulacion_comentario'),
    ]

    operations = [
        migrations.AddField(
            model_name='postulacion',
            name='comentario_oculto',
            field=models.BooleanField(default=False, verbose_name='comentario oculto a estudiantes'),
        ),
    ]
