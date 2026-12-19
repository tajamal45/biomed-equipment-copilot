# BioMed Equipment Copilot

AI-powered information-retrieval and workflow assistant for **trained hospital
biomedical engineering personnel**. Search manufacturer manuals, retrieve
model-specific maintenance information with page-level citations, draft
maintenance tickets, track manually-authorized preventive-maintenance
schedules, and reference documented spare parts.

> **Safety scope:** This is a documentation-retrieval and workflow-support
> prototype. It is **not** a medical device, clinical decision-support system,
> repair authorization system, or a substitute for manufacturer training and
> hospital procedures. AI output is never an officially approved repair
> procedure. The assistant answers only from uploaded manuals for the exact
> selected model; when documentation is insufficient it says so instead of
> guessing. It never invents fault codes, part numbers, or inspection
> intervals, and never prescribes PM intervals.

## Features

- **Dashboard** — live KPIs (equipment, manuals, open/completed tickets,
  upcoming/overdue PM), recent activity, quick actions. No fake statistics.
- **Equipment Registry** — exact manufacturer/model identity, search/filters,
  duplicate serial detection, associated manuals, maintenance history.
- **Manual Library** — multi-PDF upload (type/size/magic-byte validation,
  duplicate-hash detection, revision replacement), PyMuPDF extraction with
  pdfplumber fallback, page- and heading-preserving chunking, indexing status,
  per-page text preview.
- **AI Equipment Assistant** — RAG over exact-model manuals only, Groq or
  Gemini (user-selected, never silently switched), **BYOK** (each user pastes their own Groq/Gemini key in Settings; it lives only
  in their browser session, never stored), consent checkbox before
  excerpts are sent externally, citations `[Manual, p. N, § heading]`,
  retrieval-confidence indicator, safety warnings, and a verbatim-excerpt
  retrieval-only mode when no key is configured.
- **Maintenance Tickets** — full lifecycle, AI-assisted draft with documented
  references (no diagnosis claimed; technician must approve before saving).
- **Spare Parts Reference** — documented parts only, each tied to a manual +
  page; no generated part numbers, no substitution recommendations.
- **Preventive Maintenance** — staff-set schedules/due dates, upcoming/overdue
  tracking, department/technician filters, calendar chart.
- **Reports** — department activity, open/completed tickets, overdue PM,
  equipment records, CSV export, printable summary.
- **Security** — login, PBKDF2 password hashing, role-based access
  (Administrator / Biomedical Engineer / Technician), audit log, secrets via
  environment/Streamlit secrets only.

## Technology

Streamlit · Plotly · Pandas · SQLite + SQLAlchemy · PyMuPDF / pdfplumber ·
Groq SDK · Google GenAI SDK · lightweight BM25 retrieval (dependency-free,
reliable on Streamlit Community Cloud; optional Sentence-Transformers dense
embeddings via `USE_SENTENCE_TRANSFORMERS=1` + `pip install sentence-transformers`).

## Quick start (Windows / macOS / Linux)

```bash
git clone <your-repo-url>
cd biomed-equipment-copilot
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
```

API keys are **BYOK (bring your own key)**: after signing in, each user pastes
their own free Groq key (console.groq.com) or Gemini key (aistudio.google.com)
in **Settings** (or the key panel on the Assistant page), tap **Load models
from my key**, and pick from the dropdown of models that key can actually use. The key is kept only
in that browser session — never written to the database, disk, logs, or GitHub —
and usage counts against the user's own quota. No server API key is needed.

Optional for private deployments: set `GROQ_API_KEY` / `GEMINI_API_KEY` in
Streamlit secrets or environment variables as a shared fallback when a user has
not entered their own key. A user's own key always takes precedence.

Run:

```bash
streamlit run app.py
```

First login (only when no users exist): **`admin` / `admin123`** — change it
immediately in Settings, or set `ADMIN_USERNAME` / `ADMIN_PASSWORD` before the
first run. Create engineer/technician accounts in Settings (Administrator).

The app also works **without any API key**: the assistant then returns the
matching manual excerpts verbatim with citations (retrieval-only mode).

Optional fictional demo data (test citations before uploading a real manual):

```bash
python scripts/seed_demo.py
# Then ask, for Acme VitaMonitor X100: "What does fault code E42 mean?"
```

Models are configurable in Settings or via `GROQ_MODEL` / `GEMINI_MODEL`
(defaults: `llama-3.3-70b-versatile`, `gemini-2.5-flash` — check your
provider's current free-tier catalogue and adjust).

## Tests

```bash
python -m unittest discover -s tests -v
# or: pip install pytest && pytest -q
```

Covers: answer-with-citation, missing-answer (no fabrication), similar-model
isolation (`X100` vs `X1000`), conflicting manuals staying model-scoped,
provider-failure handling, ticket drafts, PM overdue/completion, exact-model
spare-parts search, page preservation, PDF validation, password hashing, roles.

## GitHub + Streamlit Community Cloud deployment

```bash
git init
git add .
git commit -m "BioMed Equipment Copilot MVP"
git branch -M main
git remote add origin https://github.com/<you>/biomed-equipment-copilot.git
git push -u origin main
```

Then on [share.streamlit.io](https://share.streamlit.io): **New app** → pick
the repo/branch, main file `app.py` → **Advanced settings → Secrets**, paste:

```toml
ADMIN_PASSWORD = "a-strong-password"
# No API keys needed here — users bring their own (BYOK) inside the app.
```

Deploy. `.gitignore` already excludes `secrets.toml`, the SQLite database, and
uploaded manuals.

## Security considerations

- Never commit API keys, `secrets.toml`, hospital records, or confidential /
  copyrighted manuals to GitHub. Uploaded manuals and the database live in
  `data/` and are git-ignored.
- External AI calls send only the retrieved manual excerpts for that question,
  and only after the user ticks the authorization checkbox. Do not enter
  patient-identifiable or confidential hospital information.
- Streamlit Community Cloud storage is **ephemeral**: the SQLite DB and
  uploaded manuals reset on redeploy/restart. For real hospital use, point
  `DATABASE_URL` at a managed Postgres and store manuals in object storage,
  behind hospital SSO/VPN — this prototype's built-in login is not a
  substitute for institutional identity management.
- Scanned-image PDFs have no extractable text; OCR them before upload (the app
  reports this instead of indexing nothing silently).

## Known limitations

- BM25 keyword retrieval by default (exact terminology works best; fault codes
  and part numbers retrieve well). Optional dense embeddings available.
- No OCR, no table-structure extraction, no multi-hospital tenancy.
- Free-tier AI models/quotas change; model names are configurable for that reason.
- Single-file SQLite suits a prototype/pilot, not concurrent hospital-wide use.

## Project structure

```
app.py                  Entry point: login, sidebar navigation, top bar
pages/                  Dashboard, equipment, manuals, assistant, tickets,
                        spare parts, preventive maintenance, reports, settings
core/                   Config/secrets, database, security/RBAC, UI theme
ai/                     Provider abstraction (Groq, Gemini), prompts,
                        exact-model retrieval, grounded RAG engine
document_processing/    PDF extraction, chunking, embeddings/BM25, indexing
services/               Equipment, manual, ticket, spare-parts, PM logic
database/               SQLAlchemy models (+ migrations placeholder)
tests/                  unittest suite (pytest-compatible)
.streamlit/             Theme config + secrets template
```
