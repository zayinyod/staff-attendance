"""
0022 で既存の打刻に値を設定した後、経路と記録源を必須とする。
"""
import django.db.models.deletion
from django.db import migrations, models


def code_master_field(code_type, related_name, verbose_name):
    return models.ForeignKey(
        limit_choices_to={"code_type": code_type},
        on_delete=django.db.models.deletion.PROTECT,
        related_name=related_name,
        to="attendance.codemaster",
        verbose_name=verbose_name,
    )


class Migration(migrations.Migration):

    dependencies = [
        ("attendance", "0022_set_clock_channel_and_source"),
    ]

    operations = [
        migrations.AlterField(
            model_name="clock",
            name="channel",
            field=code_master_field("clock_channel", "clock_channel_codes", "channel"),
        ),
        migrations.AlterField(
            model_name="clock",
            name="source",
            field=code_master_field("clock_source", "clock_source_codes", "source"),
        ),
    ]
