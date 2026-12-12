from django.shortcuts import render

from core.forms_helpers import bind_get_form

from . import engine
from .forms import QuoteForm


def quote(request):
    form = bind_get_form(QuoteForm, request)
    result = chart = None
    if form.is_valid():
        d = form.cleaned_data
        try:
            result = engine.quote(
                d["product"], d["age"], d["amount"], d["interest"] / 100, d.get("term")
            )
        except ValueError as exc:
            form.add_error(None, str(exc))
        else:
            table = engine.life_table(d["age"])
            chart = {
                "ages": [r["age"] for r in table],
                "survival": [round(r["lx"] / table[0]["lx"], 5) for r in table],
            }
    return render(request, "life/quote.html", {"form": form, "result": result, "chart": chart})


def table(request):
    rows = engine.life_table(0)
    return render(request, "life/table.html", {"rows": rows})
