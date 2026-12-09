import uuid

from django.db import migrations, models


def populate_match_uuids(apps, schema_editor):
    Match = apps.get_model('tournaments', 'Match')
    for match in Match.objects.all().iterator():
        match.uuid = uuid.uuid4()
        match.save(update_fields=['uuid'])


class Migration(migrations.Migration):

    dependencies = [
        ('tournaments', '0029_match_completed_at'),
    ]

    operations = [
        migrations.AddField(
            model_name='tournament',
            name='allow_self_report',
            field=models.BooleanField(
                default=False,
                help_text='Players can report a match result by scanning the QR code on the score sheet.',
                verbose_name='Allow self-reporting of results',
            ),
        ),
        migrations.AddField(
            model_name='match',
            name='uuid',
            field=models.UUIDField(editable=False, null=True),
        ),
        migrations.RunPython(populate_match_uuids, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='match',
            name='uuid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True),
        ),
    ]
