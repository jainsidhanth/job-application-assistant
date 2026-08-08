# Job Application Assistant

An AI-powered personal tool that **discovers, tailors, and tracks job applications** end to end.
Searches for target roles in NYC / Boston / Remote, tailors a resume and cover letter per job
description, drafts (never auto-sends) LinkedIn outreach and referral messages, tracks every
application through interviews, and generates interview prep from real Reddit/web-sourced
questions.

Powered by **Claude (Anthropic API)**. Fully self-hostable — no third-party platform required.

## Stack
- **Frontend:** React 19 (Tailwind, Phosphor icons, Framer Motion)
- **Backend:** FastAPI (Python)
- **Database:** MongoDB
- **AI:** Anthropic Claude (Sonnet for most generation, Opus for resume rewrites)
- **Job search:** JSearch (RapidAPI) + Adzuna
- **Interview prep:** Reddit API + Claude web search
- **Docs:** python-docx (Markdown / template → .docx export)

## Features
- **Profile** — target roles (free text, self-managed), hardcoded NYC / Boston / Remote location
  filters, structured skills/experience/education, salary & work-preference fields, company
  exclude-list, resume template upload.
- **Discover** — search live job postings per role × location, with an H1B sponsorship signal
  (JD text scan + historical employer disclosure data) and exclude-list filtering.
- **Applications** — generate a tailored resume (senior-recruiter persona) and cover letter
  (<200 words, hook opening) per job, with an **editable in-app preview** before export; draft
  hiring-manager/recruiter LinkedIn outreach and referral-ask messages (draft-only — you always
  send manually); track applied / LinkedIn-sent / referral-asked status per application.
- **Interview Prep** — log interview rounds and dates; generate a prep plan combining
  company/role-specific angles with real interview experiences sourced from Reddit and the web.

---

## Prerequisites
- An **Anthropic API key** — https://console.anthropic.com/ (Settings → API Keys). Billing enabled.
- A **JSearch (RapidAPI)** key and **Adzuna** app id/key for job search.
- A **Reddit API** app (client id/secret) for interview-prep search.
- Either **Docker** (easiest) **or** Node 20 + Python 3.11 + MongoDB installed locally.

---

## Option A — Run with Docker (recommended)

```bash
# 1. Provide your API keys (used by docker-compose)
export ANTHROPIC_API_KEY="sk-ant-..."
export JSEARCH_API_KEY="..."
export ADZUNA_APP_ID="..."
export ADZUNA_APP_KEY="..."
export REDDIT_CLIENT_ID="..."
export REDDIT_CLIENT_SECRET="..."

# 2. Build & run everything (frontend + backend + mongo)
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8001/api
- MongoDB: localhost:27017 (data persisted in a named volume)

To stop: `docker compose down` (add `-v` to also wipe the database).

---

## Option B — Run locally without Docker

### 1. MongoDB
Install and start MongoDB locally, or use a free **MongoDB Atlas** cluster and copy its
connection string.

### 2. Backend
```bash
cd backend
cp .env.example .env          # then edit .env with your keys + MONGO_URL
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-prod.txt
uvicorn server:app --host 0.0.0.0 --port 8001 --reload
```

### 3. Frontend
```bash
cd frontend
cp .env.example .env          # REACT_APP_BACKEND_URL=http://localhost:8001
yarn install
yarn start                    # opens http://localhost:3000
```

---

## Environment variables

See [`backend/.env.example`](backend/.env.example) and [`frontend/.env.example`](frontend/.env.example)
for the full list. All backend routes are served under the `/api` prefix.

---

## Deploying to production
- **Backend** → Render (`render.yaml` included, Docker-based web service).
- **Frontend** → GitHub Pages (`.github/workflows/deploy-pages.yml`, builds and deploys on push
  to `main`). Set `frontend/package.json`'s `homepage` field to your Pages URL before building.
- **Database** → MongoDB Atlas free tier; point `MONGO_URL` at it.

## Security
- Never commit real secrets. `.env` files are gitignored; only `.env.example` templates are tracked.
- Rotate any API key immediately if it is ever exposed.

## Project layout
```
backend/     FastAPI app (server.py), scoring/domain logic (domain.py), job search
             (job_search_service.py), H1B signal (h1b_data.py), Claude calls (llm_service.py),
             Reddit search (reddit_service.py), docx export (docgen.py, docgen_template.py)
frontend/    React app (src/pages: Profile, Discover, Applications, InterviewPrep)
docker-compose.yml
render.yaml
```

## License
Personal project — use freely.
