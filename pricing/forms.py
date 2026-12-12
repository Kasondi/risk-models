from django import forms


class PricingForm(forms.Form):
    frequency = forms.FloatField(
        label="Claim frequency (claims per policy per year)", min_value=0, initial=0.05
    )
    severity = forms.FloatField(label="Average claim size", min_value=0, initial=4000)
    fixed_expense = forms.FloatField(label="Fixed expense per policy", min_value=0, initial=25)
    expense_pct = forms.FloatField(label="Other expenses (% of premium)", min_value=0, max_value=99, initial=10)
    commission_pct = forms.FloatField(label="Commission (% of premium)", min_value=0, max_value=99, initial=10)
    profit_pct = forms.FloatField(label="Profit margin (% of premium)", min_value=0, max_value=99, initial=5)
    policies = forms.IntegerField(label="Number of policies", min_value=1, initial=1000)

    def clean(self):
        data = super().clean()
        total = sum(data.get(k) or 0 for k in ("expense_pct", "commission_pct", "profit_pct"))
        if total >= 100:
            raise forms.ValidationError("Expenses, commission and profit must add up to less than 100%.")
        return data
