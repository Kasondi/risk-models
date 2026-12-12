from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.forms_helpers import bind_get_form

from . import engine
from .forms import AssumptionsForm, MemberForm
from .models import Member


def valuation(request):
    member_form = MemberForm(request.POST or None)
    if request.method == "POST" and member_form.is_valid():
        member_form.save()
        return redirect(request.get_full_path())

    assumptions_form = bind_get_form(AssumptionsForm, request)
    members = list(Member.objects.all())
    result = None
    if assumptions_form.is_valid() and members:
        d = assumptions_form.cleaned_data
        assumptions = engine.Assumptions(
            discount_rate=d["discount_rate"] / 100,
            salary_growth=d["salary_growth"] / 100,
            accrual_rate=1 / d["accrual_denominator"],
        )
        data = [
            engine.MemberData(m.name, m.age, float(m.salary), float(m.service), m.retirement_age, m.sex)
            for m in members
        ]
        result = engine.value_scheme(data, assumptions)
        for row, member in zip(result["members"], members):
            row["id"] = member.pk

    return render(
        request,
        "pensions/valuation.html",
        {"assumptions_form": assumptions_form, "member_form": member_form, "result": result,
         "members": members},
    )


@require_POST
def delete_member(request, pk):
    get_object_or_404(Member, pk=pk).delete()
    return redirect("pensions:valuation")
