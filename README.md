# Factora – Know What's Real. Verify Before You Share.

Factora checks whether a news headline, article or claim is **Authentic, Fake, Misleading or Unverified** by combining independent sources. It never calls something fake just because nothing was found.

## How it works
| Engine | What it does | Role in the verdict |
|---|---|---|
| Google Fact Check Tools API | Finds existing fact-checks (publisher, rating, date, URL) | **Decides** the verdict (close matches only) |
| GDELT DOC 2.0 | Finds related articles from many publishers | Context only – coverage is not proof |
| Local ML model | TF-IDF + Logistic Regression from [AmadiWoldu/fake-news-detection](https://github.com/AmadiWoldu/fake-news-detection) (pre-trained model file included) | Weak writing-style hint, never decides alone |
| FEVER | Integration point only (`backend/engines/fever_engine.py`) | Not enabled – the FEVER repo has dataset tooling, no trained verifier |

All engines run in parallel (`asyncio`). If one fails, the others still report, and the report lists unavailable services. No averaged "confidence %" is shown.

**Known limits:** the ML model was trained on one public dataset and mostly learns writing style, so it does not know whether new events are true. Fact-check coverage is limited, so many real stories will be "Unverified". GDELT allows ~1 request per 5 seconds, so a check can take 10–30 s.

## Project structure
```
Factora/
├── backend/        FastAPI app (main.py, controller.py, engines/, services/, database/, models/, tests/)
├── frontend/       React + Vite app (src/pages, src/components, src/services)
├── render.yaml     Render backend blueprint
├── .env.example    placeholders only
└── .gitignore
```

## Run locally on Windows (VS Code)
Install [Python 3.12](https://www.python.org/downloads/) (tick "Add to PATH"), [Node.js LTS](https://nodejs.org/) and [Git](https://git-scm.com/). Get a free key: Google Cloud Console → enable "Fact Check Tools API" → Credentials → Create API key.

**Backend** (VS Code → Terminal → New Terminal, PowerShell):
```powershell
copy .env.example .env          # then open .env and paste your key
cd backend
python -m venv .venv            # private Python environment
.\.venv\Scripts\Activate.ps1    # activate it (if blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned)
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```
Check http://localhost:8000/api/health – it should say `"google_key_configured": true`.

**Frontend** (second terminal):
```powershell
cd frontend
copy .env.example .env          # VITE_API_URL=http://localhost:8000
npm install
npm run dev
```
Open http://localhost:5173.

**Tests:** `pip install -r requirements-dev.txt` then `python -m pytest tests` (inside `backend`).

## 1. Upload to GitHub
1. github.com → **+** → **New repository** → name `factora` → leave "Add README/.gitignore" **unchecked** → **Create**.
2. In the project root:
```powershell
git init                                   # start tracking
git add .                                  # stage files (.gitignore keeps .env out)
git status                                 # CHECK: ".env" must NOT be listed
git commit -m "Initial commit: Factora"    # save a snapshot
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/factora.git
git push -u origin main                    # upload (log in when asked)
```
If you ever pushed a key by mistake, delete that key in Google Cloud and create a new one.

## 2. Deploy the backend on Render (do this first)
1. render.com → sign up with GitHub → **New +** → **Web Service** → pick `factora`.
2. Settings: **Root Directory** `backend` · **Runtime** Python 3 · **Build Command** `pip install -r requirements.txt` · **Start Command** `uvicorn main:app --host 0.0.0.0 --port $PORT` · Instance **Free**.
   (Or use **New + → Blueprint**, which reads `render.yaml`.)
3. **Environment**: `PYTHON_VERSION` = `3.12.7`, `GOOGLE_FACTCHECK_API_KEY` = your key, `ALLOWED_ORIGINS` = `http://localhost:5173` for now.
4. Deploy. Open `https://YOUR-SERVICE.onrender.com/api/health`.

Free Render sleeps after ~15 min idle (first request takes ~30–60 s) and its disk is wiped on redeploy, so **history is lost on redeploy**. For permanent history use a paid disk or add PostgreSQL (only `backend/database/db.py` needs changing).

## 3. Deploy the frontend on Vercel
1. vercel.com → sign up with GitHub → **Add New → Project** → import `factora`.
2. **Root Directory:** `frontend` · **Framework:** Vite · **Build Command:** `npm run build` · **Output Directory:** `dist`.
3. **Environment Variables:** `VITE_API_URL` = `https://YOUR-SERVICE.onrender.com` (no trailing slash). This value is public; never put secret keys in Vercel variables for the frontend.
4. **Deploy** → you get `https://factora-xxxx.vercel.app`.

## 4. Connect them (CORS)
In Render → your service → **Environment** → set `ALLOWED_ORIGINS` = `https://factora-xxxx.vercel.app` (exact URL, no trailing slash; separate several with commas). Render restarts automatically.

**Auto-redeploy:** after this, `git add . && git commit -m "change" && git push` redeploys both Vercel and Render. If you change `VITE_API_URL`, click **Redeploy** in Vercel (variables are baked in at build time).

## Troubleshooting
| Problem | Fix |
|---|---|
| Browser console: *CORS policy blocked* | `ALLOWED_ORIGINS` on Render must exactly equal your Vercel URL (https, no `/` at end). |
| "Cannot reach the Factora server" | Render is waking up – wait 60 s. Check `VITE_API_URL` and redeploy Vercel after changing it. |
| Vercel 404 when refreshing `/history` | `frontend/vercel.json` must exist (it rewrites all routes to `index.html`). Root Directory must be `frontend`. |
| Vercel build fails: `vite: not found` | Root Directory is wrong; set it to `frontend`. |
| Render build fails on scikit-learn | Set `PYTHON_VERSION` = `3.12.7`. |
| Report shows Google "Not configured" | Key missing in Render environment; add it and redeploy. |
| Google "Unavailable" | Key invalid, API not enabled, or quota used up (check Google Cloud Console). |
| GDELT "Unavailable" | GDELT is rate-limited or temporarily down; retry in a minute. |
| 429 Too many requests | Built-in limit (10 checks/min per IP); change `RATE_LIMIT_PER_MINUTE`. |
| PowerShell won't activate venv | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then retry. |
| `.env` appears in `git status` | Run `git rm --cached .env` and commit; make sure `.gitignore` is in the root. |

## Security notes
The Google key lives only on the backend (Render environment). The browser never sees it. URL fetching blocks private/internal addresses. History is separated by an anonymous browser ID.
