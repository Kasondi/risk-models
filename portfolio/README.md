# Portfolio / CV website

A full-stack personal site: your CV (profile, experience, education, skills), a contact form, and a **projects section that fills itself from GitHub**. When you create or push to a repository, it shows up on the site without you doing anything.

| Layer    | Tech |
|----------|------|
| Backend  | Django 5 + Django REST Framework, PostgreSQL (SQLite locally), Django admin as your CMS |
| Frontend | React 18 + TypeScript + Vite, React Router, Markdown rendering of READMEs |
| Hosting  | One Docker image (Django serves the API **and** the built React app via WhiteNoise); Render blueprint (`/render.yaml`) included |
| Automation | Hourly GitHub Action + GitHub webhooks + a "Sync now" button in the admin |

```
portfolio/
├── backend/            Django project
│   ├── config/         settings, urls
│   └── core/           models, API, GitHub sync, admin, tests
├── frontend/           React app (src/pages, src/components)
├── Dockerfile          builds the frontend, then runs Django + gunicorn
(render.yaml at the repo root: one-click deploy on Render, web service + Postgres)
```

## How the auto-update works

Every GitHub repository you own becomes a **Project**. A sync:

- **adds new repos** (title from the repo name, summary from the repo description, page content from the README);
- **refreshes existing ones** (stars, language, topics, README when you push);
- **hides repos you delete** (it never deletes your edits).

A sync runs in three ways:

1. **Every hour**, via `.github/workflows/portfolio-sync.yml`. This is what picks up brand-new repositories.
2. **Instantly**, via a GitHub webhook on push/edit events.
3. **On demand**, via the **Sync from GitHub now** button in *Admin → Projects*, or `python manage.py sync_github`.

You keep control in the admin:

- **Visible**: show or hide a project.
- **Featured**: pin a project to the home page.
- **Lock content**: keep your own title and description; the sync then only updates the stats.

You can also add projects that aren't on GitHub (Excel models, papers and so on).

> **Private repos:** they're imported but **hidden by default**, so nothing private goes public by accident. Tick *Visible* in the admin, or set `GITHUB_PUBLISH_PRIVATE_REPOS=1`. Links to private repos are never shown to visitors. To see private repos at all, the sync needs a `GITHUB_TOKEN`.

## Run it locally

You need Python 3.12+ and Node 20+.

```bash
# Backend (terminal 1)
cd portfolio/backend
python -m venv ../.venv && source ../.venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # then edit values
python manage.py migrate
python manage.py seed_portfolio   # loads your CV from backend/content/cv.json
python manage.py createsuperuser  # your admin login
python manage.py sync_github      # pull in your repos
python manage.py runserver        # http://localhost:8000/admin

# Frontend (terminal 2)
cd portfolio/frontend
npm install
npm run dev                       # http://localhost:5173 (proxies /api to Django)
```

Your CV content lives in `backend/content/cv.json` and is loaded by `seed_portfolio`. It only fills empty sections, so edits made in the admin are kept. After changing the file, run `python manage.py seed_portfolio --replace` to reload it (projects synced from GitHub are never touched). Day-to-day edits, a photo URL and a CV link go in <http://localhost:8000/admin>.

Run the tests with `python manage.py test` (backend) and `npm run build` (frontend, includes type-checking).

## Deploy (Render, free tier)

1. Push this repo to GitHub, then in Render choose **New → Blueprint** and select it. `render.yaml` creates the web service and a Postgres database, and generates `DJANGO_SECRET_KEY`, `SYNC_API_TOKEN` and `GITHUB_WEBHOOK_SECRET`.
2. Optional: set `GITHUB_TOKEN` to a [fine-grained token](https://github.com/settings/personal-access-tokens) with *Metadata: read* and *Contents: read* on all your repos.
3. Open the Render **Shell** and run `python manage.py createsuperuser`, `python manage.py seed_portfolio` and `python manage.py sync_github`.
4. **Hourly auto-sync:** in this GitHub repo, go to *Settings → Secrets and variables → Actions* and add:
   - `PORTFOLIO_URL`: your site URL, e.g. `https://portfolio-xxxx.onrender.com`
   - `PORTFOLIO_SYNC_TOKEN`: the `SYNC_API_TOKEN` value from Render
5. **Instant updates (optional):** in a repo's *Settings → Webhooks*, add:
   - Payload URL: `https://<your-site>/api/github/webhook/`
   - Content type: `application/json`
   - Secret: your `GITHUB_WEBHOOK_SECRET`
   - Events: *Pushes* and *Repositories*

   (A GitHub App or org webhook covers all repos at once. The hourly sync catches new repos either way.)

The Docker image runs on any container host too (Fly.io, Railway, a VPS). Set the same environment variables there; see `backend/.env.example`.

> **CV file uploads:** free hosts usually wipe local disk on redeploy. Put your CV PDF somewhere permanent (Google Drive, or a file in a GitHub repo) and paste the link into *Profile → CV url*.

## API

| Endpoint | Description |
|---|---|
| `GET /api/profile/` | Profile / about |
| `GET /api/projects/?search=&language=&ordering=-stars` | Visible projects |
| `GET /api/projects/<slug>/` | Project detail (README markdown) |
| `GET /api/experience/`, `/api/education/`, `/api/skills/` | CV sections |
| `GET /api/stats/` | Counts and languages |
| `POST /api/contact/` | Contact form (rate limited, honeypot spam filter) |
| `POST /api/sync/` | Full GitHub sync, needs `Authorization: Bearer <SYNC_API_TOKEN>` |
| `POST /api/github/webhook/` | GitHub webhook receiver (HMAC-SHA256 verified) |
