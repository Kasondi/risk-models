from django import forms

from .models import Member


class MemberForm(forms.ModelForm):
    class Meta:
        model = Member
        fields = ["name", "sex", "age", "salary", "service", "retirement_age"]


class AssumptionsForm(forms.Form):
    discount_rate = forms.FloatField(label="Discount rate (%)", initial=4.0, min_value=0, max_value=20)
    salary_growth = forms.FloatField(label="Salary growth (%)", initial=3.0, min_value=-5, max_value=20)
    accrual_denominator = forms.IntegerField(
        label="Accrual rate 1/…", initial=60, min_value=1, max_value=200,
        help_text="60 means 1/60th of final salary per year of service.",
    )
