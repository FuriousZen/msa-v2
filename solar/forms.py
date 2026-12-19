from datetime import date

from django import forms

from solar.models import Installation


class ProjectForm(forms.Form):
    city = forms.CharField(max_length=80, required=False)
    residential = forms.TypedChoiceField(label="Property", choices=[("", "Unknown"), ("yes", "Residential"), ("no", "Commercial")], required=False, empty_value=None, coerce=lambda x: x == "yes")
    issued = forms.DateField(label="Permit issued", initial=date.today, widget=forms.DateInput(attrs={"type": "date"}))
    installer = forms.CharField(max_length=100, required=False)
    cost = forms.FloatField(label="Valuation ($)", required=False, min_value=.01, max_value=100000000)
    size_kw = forms.FloatField(label="System size (kW)", required=False, min_value=.01, max_value=100000)
    tilt = forms.FloatField(label="Tilt from horizontal (°)", required=False, min_value=0, max_value=90)
    battery = forms.TypedChoiceField(label="Battery storage", choices=[("", "Unknown"), ("yes", "Yes"), ("no", "No")], required=False, empty_value=None, coerce=lambda x: x == "yes")
    mount = forms.CharField(max_length=40, required=False)
    work_type = forms.CharField(max_length=40, required=False)
    permit_type = forms.CharField(max_length=40, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in ("city", "installer", "mount", "work_type", "permit_type"):
            self.fields[field].widget.attrs["list"] = field + "-options"
            self.fields[field].widget.attrs["placeholder"] = "Choose or type"

    def clean(self):
        data = super().clean()
        for field in ("city", "installer", "mount", "work_type", "permit_type"):
            if data.get(field) == "":
                data[field] = "Other / unknown" if field == "installer" else "Unknown"
        return data

    def clean_issued(self):
        value = self.cleaned_data["issued"]
        if not 1900 <= value.year <= date.today().year + 1:
            raise forms.ValidationError("Use a date from 1900 through next year.")
        return value


class RecordForm(ProjectForm):
    finished = forms.DateField(label="Completion date", widget=forms.DateInput(attrs={"type": "date"}))

    def clean(self):
        row = super().clean()
        if "issued" in row and "finished" in row:
            if (date.today() - row["issued"]).days < 365:
                raise forms.ValidationError("Use a permit issued at least a year ago to allow equal follow-up.")
            if row["finished"] > date.today() or not 0 <= (row["finished"] - row["issued"]).days <= 365:
                raise forms.ValidationError("Use an observed closure within 365 days of issue, no later than today.")
            elif Installation.objects.filter(**row).exists():
                raise forms.ValidationError("A matching record already exists. Restore it if previously removed.")
        return row
