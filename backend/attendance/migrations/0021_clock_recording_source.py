"""
打刻に記録時刻・経路・記録源を追加し、経路と記録源のコードを投入する。

channel / source は、既存の打刻を 0022 で移行するまで NULL を許可する。
"""
import django.db.models.deletion
from django.db import migrations, models


CLOCK_CODE_SEEDS = [
    ("clock_channel", "0", "Web"),
    ("clock_channel", "1", "CLI"),
    ("clock_channel", "2", "API"),
    ("clock_channel", "3", "Agent"),
    ("clock_source", "0", "Server"),
    ("clock_source", "1", "PC Log"),
    ("clock_source", "2", "Declared"),
]


def seed_clock_codes(apps, schema_editor):
    CodeMaster = apps.get_model("attendance", "CodeMaster")

    for code_type, code, description in CLOCK_CODE_SEEDS:
        CodeMaster.objects.get_or_create(
            code_type=code_type,
            code=code,
            defaults={"description": description},
        )


def code_master_field(code_type, related_name, verbose_name):
    return models.ForeignKey(
        null=True,
        limit_choices_to={"code_type": code_type},
        on_delete=django.db.models.deletion.PROTECT,
        related_name=related_name,
        to="attendance.codemaster",
        verbose_name=verbose_name,
    )


class Migration(migrations.Migration):

    dependencies = [
        ("attendance", "0020_remove_workflow_fields_from_details"),
    ]

    operations = [
        # 逆操作は行わない。0016 と同じく、参照中のコードを削除すると ProtectedError となるため
        migrations.RunPython(seed_clock_codes, migrations.RunPython.noop),
        migrations.AddField(
            model_name="clock",
            name="recorded_at",
            field=models.DateTimeField(editable=False, null=True, verbose_name="recorded at"),
        ),
        migrations.AddField(
            model_name="clock",
            name="channel",
            field=code_master_field("clock_channel", "clock_channel_codes", "channel"),
        ),
        migrations.AddField(
            model_name="clock",
            name="source",
            field=code_master_field("clock_source", "clock_source_codes", "source"),
        ),
    ]
