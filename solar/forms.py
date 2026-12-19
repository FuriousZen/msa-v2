from datetime import date

from django import forms

from solar.companies import CHOICES
from solar.models import Installation


class ProjectForm(forms.Form):
    city = forms.ChoiceField(choices=Installation._meta.get_field("city").choices)
    residential = forms.TypedChoiceField(label="Property", choices=[("yes", "Residential"), ("no", "Non-residential")], coerce=lambda x: x == "yes")
    issued = forms.DateField(label="Permit issued", initial=date.today, widget=forms.DateInput(attrs={"type": "date"}))
    installer = forms.ChoiceField(choices=[(c, c) for c in CHOICES])
    cost = forms.FloatField(label="Permit valuation ($, optional)", required=False, min_value=.01, max_value=100000000)

    def clean_issued(self):
        value = self.cleaned_data["issued"]
        if not 2015 <= value.year <= date.today().year + 1:
            raise forms.ValidationError("Use a date from 2015 through next year.")
        return value


class RecordForm(ProjectForm):
    finished = forms.DateField(label="Permit closed", widget=forms.DateInput(attrs={"type": "date"}))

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
