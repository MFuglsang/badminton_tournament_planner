from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tournaments', '0027_alter_division_group_count'),
    ]

    operations = [
        migrations.AlterField(
            model_name='division',
            name='discipline',
            field=models.CharField(choices=[('single', 'Singles'), ('double', 'Doubles'), ('mixed', 'Mixed doubles'), ('free_double', 'Free doubles')], default='single', max_length=15, verbose_name='Discipline'),
        ),
    ]
