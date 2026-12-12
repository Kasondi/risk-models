# risk-models

Simple actuarial models built with Python and Django. No frontend framework and
no build step: Django templates, one CSS file and Chart.js (bundled in
`core/static`). Data is stored in SQLite.

## Models

| App | What it does |
| --- | --- |
| `life` | Prices whole life, term and endowment insurance and life annuities with Orange Book tables (AM92 select and ultimate, PMA92C20, PFA92C20). Shows the life tables and a survival chart. |
| `pricing` | Builds a gross premium from claim frequency, claim size, expenses, commission and profit, with a sensitivity table. |
| `pensions` | Values a defined benefit pension scheme (projected unit credit) using PMA92C20 for men and PFA92C20 for women. Members are stored in the database. |
| `risk` | Company risk model: kept separate and not built yet. |

Each app keeps its maths in `engine.py`, which is plain Python with no Django
code, so you can test it or use it on its own. The pensions engine reuses the
life engine's mortality and annuity functions.

## Mortality tables

The tables are the ones in the Orange Book ("Formulae and Tables for
Examinations"). The rates in `life/tables/` were taken unchanged from the
official 92-series file published by the Institute and Faculty of Actuaries
(CMI): https://www.actuaries.org.uk/documents/92-series-base-mortality-tables-complete-set

- `am92.csv`: AM92 two-year select (`q[x]`, `q[x-1]+1`) and ultimate (`qx`), ages 17–120.
- `pma92.csv`, `pfa92.csv`: PMA92 and PFA92 base (1992) rates, ages 20–120. The
  app projects them to 2020 with the CMI 92-series reduction factors
  (`improvement_factor` in `life/engine.py`) to give PMA92C20 and PFA92C20.

The tests check the app against values printed in the Orange Book, for example
AM92 ä40 = 20.005 and ä[40] = 20.009 at 4%, PMA92C20 ä65 = 13.666 and
PFA92C20 ä65 = 14.871 at 4%.

CMI tables are subject to the CMI's terms of use. This repository is private;
check those terms before publishing the tables anywhere public.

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
