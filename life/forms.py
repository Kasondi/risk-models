from django import forms

from .engine import PRODUCTS, TABLES, get_table


class QuoteForm(forms.Form):
    product = forms.ChoiceField(choices=PRODUCTS.items(), initial="term")
    table = forms.ChoiceField(label="Mortality table", choices=TABLES.items(), initial="AM92")
    select = forms.BooleanField(
        label="Use select rates (AM92 only)", required=False, initial=False,
        help_text="For a life who has just bought the policy: ä[x] instead of äx.",
    )
    age = forms.IntegerField(min_value=17, max_value=119, initial=40)
    amount = forms.FloatField(
        label="Sum assured / yearly annuity payment", min_value=0, initial=100000
    )
    term = forms.IntegerField(
        label="Term (years)", min_value=1, max_value=100, required=False, initial=20,
        help_text="Needed for term and endowment insurance.",
    )
    interest = forms.FloatField(label="Interest rate (%)", min_value=0, max_value=20, initial=4.0)

    def clean(self):
        data = super().clean()
        if data.get("product") in ("term", "endowment") and not data.get("term"):
            self.add_error("term", "Enter a term for this product.")
        table = data.get("table")
        if table and data.get("select") and not get_table(table).has_select:
            self.add_error("select", f"{table} has no select rates. Choose AM92 or untick this.")
        if table and data.get("age") is not None:
            try:
                get_table(table).check_age(data["age"], data.get("select", False))
            except ValueError as exc:
                self.add_error("age", str(exc))
        return data


class TableForm(forms.Form):
    table = forms.ChoiceField(label="Mortality table", choices=TABLES.items(), initial="AM92")
