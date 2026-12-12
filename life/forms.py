from django import forms

from .engine import PRODUCTS


class QuoteForm(forms.Form):
    product = forms.ChoiceField(choices=PRODUCTS.items(), initial="term")
    age = forms.IntegerField(min_value=0, max_value=100, initial=40)
    amount = forms.FloatField(
        label="Sum assured / yearly annuity payment", min_value=0, initial=100000
    )
    term = forms.IntegerField(
        label="Term (years)", min_value=1, max_value=80, required=False, initial=20,
        help_text="Needed for term and endowment insurance.",
    )
    interest = forms.FloatField(label="Interest rate (%)", min_value=0, max_value=20, initial=5.0)

    def clean(self):
        data = super().clean()
        if data.get("product") in ("term", "endowment") and not data.get("term"):
            self.add_error("term", "Enter a term for this product.")
        return data
