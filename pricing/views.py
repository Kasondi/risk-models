from django.shortcuts import render

from core.forms_helpers import bind_get_form

from . import engine
from .forms import PricingForm


def price(request):
    form = bind_get_form(PricingForm, request)
    result = None
    if form.is_valid():
        d = form.cleaned_data
        inputs = engine.PricingInputs(
            frequency=d["frequency"],
            severity=d["severity"],
            fixed_expense=d["fixed_expense"],
            expense_pct=d["expense_pct"] / 100,
            commission_pct=d["commission_pct"] / 100,
            profit_pct=d["profit_pct"] / 100,
            policies=d["policies"],
        )
        try:
            result = engine.price(inputs)
        except ValueError as exc:
            form.add_error(None, str(exc))
    return render(request, "pricing/price.html", {"form": form, "result": result})
