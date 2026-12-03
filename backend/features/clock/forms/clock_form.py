from django import forms
from django.utils import timezone
from django.forms import ModelForm
from attendance.models import Clock
from decimal import Decimal
from ..usecases import ClockEntry


class ClockForm(ModelForm):
    class Meta:
        STEP_NUMBER = "0.25"
        model = Clock

        fields = ["date_stamp", "time_stamp", "clock", "break_time", "location"]
        labels = {
            "date_stamp": "date (declared)",
            "time_stamp": "time (declared)",
            "clock": "in/out",
            "break_time": "break time",
            "location": "location",
        }
        widgets = {
            "date_stamp": forms.NumberInput(attrs={"type": "date"}),
            "time_stamp": forms.NumberInput(attrs={"type": "time"}),
            "break_time": forms.NumberInput(attrs={
                "step": STEP_NUMBER,
                "min": "0.00",
                "max": "24.00",
            }),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)

        self.fields["clock"].label_from_instance = lambda obj: obj.description
        self.fields["location"].label_from_instance = lambda obj: obj.description

        self.initialize_declared_fields()
        self.initialize_fields()

    def initialize_declared_fields(self):
        """
        日付・時刻は申告の欄とし、空欄の場合はサーバーの時刻で記録する
        """
        for name in ["date_stamp", "time_stamp"]:
            self.fields[name].required = False
            self.fields[name].initial = None
        self.fields["time_stamp"].help_text = (
            "Leave `date` and `time` empty to record the server time. "
            "Enter both only to declare a different time."
        )

    def initialize_fields(self):
        if self.user:
            codes = ClockEntry.clock_codes()
            to_in = codes.get("to_in")
            to_out = codes.get("to_out")
            break_time, location, has_in_record = ClockEntry.get_in_breaktime_and_location(self.user)
            self.fields["clock"].initial = to_out if has_in_record else to_in
            if has_in_record:
                self.fields["break_time"].initial = break_time
                self.fields["location"].initial = location

        for field in self.fields.values():
            field.widget.attrs.update({
                "class": "input",
                "placeholder": field.label,
            })

    def clean(self):
        """
        申告の日付・時刻の片方のみの入力と、IN打刻が存在しない日のOUT打刻を防ぐ
        """
        cleaned_data = super().clean()
        clock = cleaned_data.get("clock")
        date_stamp = cleaned_data.get("date_stamp")
        time_stamp = cleaned_data.get("time_stamp")

        # 入力の誤りで値が得られない欄は、各欄のエラーとして既に報告されている
        if any(name in self.errors for name in ["date_stamp", "time_stamp"]):
            return cleaned_data

        if (date_stamp is None) != (time_stamp is None):
            raise forms.ValidationError(
                "Enter both `date` and `time` to declare a time, or leave both empty."
            )

        # 日付が空欄の場合は、サーバーの時刻 [当日] で記録する
        date_stamp = date_stamp or timezone.localdate()

        if not self.user or clock is None:
            return cleaned_data

        to_out = ClockEntry.clock_codes().get("to_out")
        if clock == to_out and not ClockEntry.has_in_record(self.user, date_stamp):
            raise forms.ValidationError(
                "Cannot clock out without a clock-in record on the same date."
            )

        return cleaned_data

    def clean_break_time(self):
        break_time = self.cleaned_data.get("break_time")

        if break_time % Decimal(self.Meta.STEP_NUMBER) != 0:
            raise forms.ValidationError("`Break time` must be in increments of 0.25.")
        return break_time
