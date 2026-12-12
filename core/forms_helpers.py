def bind_get_form(form_class, request):
    """Bind a form to the query string, or to its initial values on first visit,
    so each page shows a worked example straight away."""
    if request.GET:
        return form_class(request.GET)
    initial = {name: field.initial for name, field in form_class.base_fields.items()}
    return form_class(initial)
