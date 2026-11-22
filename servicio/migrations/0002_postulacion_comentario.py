import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('servicio', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='postulacion',
            name='comentario',
            field=models.TextField(blank=True, verbose_name='cómo te fue en el servicio'),
        ),
        migrations.AddField(
            model_name='postulacion',
            name='calificacion',
            field=models.PositiveSmallIntegerField(blank=True, null=True, validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(5)], verbose_name='calificación'),
        ),
        migrations.AddField(
            model_name='postulacion',
            name='fecha_comentario',
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
