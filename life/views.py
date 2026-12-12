from django.shortcuts import render

from core.forms_helpers import bind_get_form

from . import engine
from .forms import QuoteForm, TableForm


def quote(request):
    form = bind_get_form(QuoteForm, request)
    result = chart = None
    if form.is_valid():
        d = form.cleaned_data
        try:
            result = engine.quote(
                d["product"], d["age"], d["amount"], d["interest"] / 100, d.get("term"),
                table=d["table"], select=d["select"],
            )
        except ValueError as exc:
            form.add_error(None, str(exc))
        else:
            ages, probs = engine.survival_curve(d["age"], d["table"], d["select"])
            chart = {"ages": ages, "survival": [round(p, 5) for p in probs]}
    return render(request, "life/quote.html", {"form": form, "result": result, "chart": chart})


def table(request):
    form = bind_get_form(TableForm, request)
    code = form.cleaned_data["table"] if form.is_valid() else engine.DEFAULT_TABLE
    t = engine.get_table(code)
    return render(request, "life/table.html", {
        "form": form, "table": t, "rows": engine.life_table(code),
    })
