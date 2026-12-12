# risk-models

Simple actuarial models built with Python and Django. No frontend framework and
no build step: Django templates, one CSS file and Chart.js (bundled in
`core/static`). Data is stored in SQLite.

## Models

| App | What it does |
| --- | --- |
| `life` | Prices whole life, term and endowment insurance and life annuities. Shows a life table and a survival chart. |
| `pricing` | Builds a gross premium from claim frequency, claim size, expenses, commission and profit, with a sensitivity table. |
| `pensions` | Values a defined benefit pension scheme (projected unit credit). Members are stored in the database. |
| `risk` | Company risk model: kept separate and not built yet. |

Each app keeps its maths in `engine.py`, which is plain Python with no Django
code, so you can test it or use it on its own. The pensions engine reuses the
life engine's mortality and annuity functions.

Mortality uses the Standard Ultimate Life Table (Gompertz–Makeham:
A = 0.00022, B = 2.7×10⁻⁶, c = 1.124) from Dickson, Hardy & Waters,
*Actuarial Mathematics for Life Contingent Risks*.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000. To use the admin at `/admin/`, first run
`python manage.py createsuperuser`.

## Tests

```bash
python manage.py test
```

## Layout

```
config/     settings and URLs
core/       home page, base template, CSS, Chart.js
life/       engine.py, forms, views, templates, tests
pricing/    same structure
pensions/   same structure, plus the Member model
risk/       placeholder for the company risk model
```

For production, set the `DJANGO_SECRET_KEY` environment variable and set
`DJANGO_DEBUG=0`.
