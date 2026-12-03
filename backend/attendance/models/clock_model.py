from django.db import models
from django.conf import settings
from decimal import Decimal
from util.now import Now
from .code_master import CodeMaster


class Clock(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="clocks",
        verbose_name="username",
    )
    date_stamp = models.DateField(
        default=Now.date_str,
        verbose_name="date",
    )
    time_stamp = models.TimeField(
        default=Now.time_str,
        verbose_name="time",
    )
    clock = models.ForeignKey(
        CodeMaster,
        on_delete=models.PROTECT,
        limit_choices_to={"code_type": "clock"},
        related_name="clock_codes",
        verbose_name="in/out",
    )
    break_time = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=Decimal("1.00"),
        verbose_name="breaktime",
    )
    location = models.ForeignKey(
        CodeMaster,
        on_delete=models.PROTECT,
        limit_choices_to={"code_type": "location"},
        related_name="location_codes",
    )
    # 打刻を記録したサーバーの時刻。0021 以前の打刻は不明のため空とする
    recorded_at = models.DateTimeField(
        null=True,
        editable=False,
        verbose_name="recorded at",
    )
    channel = models.ForeignKey(
        CodeMaster,
        on_delete=models.PROTECT,
        limit_choices_to={"code_type": "clock_channel"},
        related_name="clock_channel_codes",
        verbose_name="channel",
    )
    source = models.ForeignKey(
        CodeMaster,
        on_delete=models.PROTECT,
        limit_choices_to={"code_type": "clock_source"},
        related_name="clock_source_codes",
        verbose_name="source",
    )

    class Meta:
        unique_together = ("user", "date_stamp", "clock")

    def __str__(self):
        return f"[{self.clock.description}] {self.date_stamp}: {self.user.username}"
