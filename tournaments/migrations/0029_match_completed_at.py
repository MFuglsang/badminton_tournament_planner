from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tournaments', '0028_division_free_double_discipline'),
    ]

    operations = [
        migrations.AddField(
            model_name='match',
            name='completed_at',
            field=models.DateTimeField(blank=True, null=True, verbose_name='Completed at'),
        ),
    ]
