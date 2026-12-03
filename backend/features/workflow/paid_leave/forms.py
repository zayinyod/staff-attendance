from django import forms
from attendance.models import PaidLeave


class PaidLeaveRequestForm(forms.ModelForm):
    class Meta:
        model = PaidLeave

        fields = ["start_date", "end_date", "reason"]
        labels = {
            "start_date": "start date",
            "end_date": "end date",
            "reason": "provide the reason if necessary.",
        }
        widgets = {
            "start_date": forms.NumberInput(attrs={"type": "date"}),
            "end_date": forms.NumberInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)

        self.initialize_fields()

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get("start_date")
        end_date = cleaned_data.get("end_date")

        # 同じ日 [1 日のみの申請] は許可する
        if start_date and end_date and start_date > end_date:
            self.add_error("end_date", "`End date` must be on or after `Start date`.")

        return cleaned_data

    def initialize_fields(self):
        for field in self.fields.values():
            field.widget.attrs.update({
                "class": "input",
                "placeholder": field.label,
            })
