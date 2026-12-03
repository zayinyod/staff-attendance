"""
既存の打刻に経路と記録源を設定する。

既存の打刻は画面の入力値で記録したため、経路を Web、記録源を Declared [申告] とする。
記録時刻は不明のため空のままとする。
"""
from django.db import migrations

WEB_CHANNEL_CODE = "0"
DECLARED_SOURCE_CODE = "2"


def set_channel_and_source(apps, schema_editor):
    CodeMaster = apps.get_model("attendance", "CodeMaster")
    Clock = apps.get_model("attendance", "Clock")

    web = CodeMaster.objects.get(code_type="clock_channel", code=WEB_CHANNEL_CODE)
    declared = CodeMaster.objects.get(code_type="clock_source", code=DECLARED_SOURCE_CODE)

    Clock.objects.filter(channel__isnull=True).update(channel=web)
    Clock.objects.filter(source__isnull=True).update(source=declared)


class Migration(migrations.Migration):

    dependencies = [
        ("attendance", "0021_clock_recording_source"),
    ]

    operations = [
        # 逆操作では 0021 の逆操作で項目ごと削除されるため、何もしない
        migrations.RunPython(set_channel_and_source, migrations.RunPython.noop),
    ]
