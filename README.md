# ☕ Cafe Dhara – React + Django + PostgreSQL

Frozen / Kirana / Use & throw items, green-yellow-red status, dashboard with tables + bar/pie charts,
used-vs-actual stock check, and a monthly report (most used items and cost).

```
backend/   Django + Django REST Framework (token login)  -> host on Render (free web service)
frontend/  React (Vite)                                   -> host on Render Static Site (free) or Vercel
database   PostgreSQL                                     -> Supabase (free)
```

Status rules: 🟢 Full = at full stock · 🟡 In use = partly used · 🔴 Out/refill = 0 or at/below "Refill at".

## 1. Run on your computer first

Backend (Python 3.12):

```bash
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export DEBUG=1                                          # Windows PowerShell: $env:DEBUG="1"
python manage.py migrate
python manage.py createsuperuser                        # this is your login
python manage.py runserver                              # http://localhost:8000
```

Frontend (Node 18+), in a second terminal:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev                                             # http://localhost:5173
```

Locally it uses SQLite automatically. Run `python manage.py test` to check the API.

## 2. Put the code on GitHub

Create a new GitHub repo and push the whole `cafe-inventory` folder (the `.gitignore` is included).

## 3. Database on Supabase

1. supabase.com > New project. Pick a region near you and set a **database password** (save it).
2. Click **Connect** at the top of the project > **Session pooler** > copy the string:
   `postgresql://postgres.PROJECTREF:[YOUR-PASSWORD]@aws-0-REGION.pooler.supabase.com:5432/postgres`
3. Replace `[YOUR-PASSWORD]` with your password and add `?sslmode=require` at the end.
   If the password has special characters (@ : / # ?), URL-encode them or choose a simpler password.
4. Use the **session pooler**, not the "direct connection": Render connects over IPv4, and the direct host is IPv6 only on the free plan.

## 4. Backend on Render

1. render.com > New > **Web Service** > connect your GitHub repo.
2. Settings: **Root Directory** `backend` · **Runtime** Python 3 · **Instance type** Free
   - Build Command: `./build.sh`
   - Start Command: `python manage.py migrate --no-input && python manage.py ensure_admin && gunicorn config.wsgi:application`
   - Health Check Path: `/health/`
3. Environment variables:
   | Key | Value |
   |---|---|
   | `PYTHON_VERSION` | `3.12.8` |
   | `SECRET_KEY` | any long random text |
   | `DATABASE_URL` | the Supabase session-pooler string from step 3 |
   | `CORS_ORIGINS` | add after step 5 (your frontend URL) |
   | `DJANGO_SUPERUSER_USERNAME` | your login name |
   | `DJANGO_SUPERUSER_PASSWORD` | a strong password |
4. Create Web Service. When it is live, open `https://YOUR-API.onrender.com/health/` – you should see `{"ok": true}`.
   Migrations run on every start and your login user is created automatically (free Render has no shell).

## 5. Frontend (choose one)

**A. Render Static Site (free, always on)**
New > **Static Site** > same repo. Root Directory `frontend` · Build `npm install && npm run build` · Publish Directory `dist`.
Environment variable: `VITE_API_URL` = `https://YOUR-API.onrender.com` (no trailing slash).

**B. Vercel**
Import the repo, set Root Directory `frontend` (Vite is detected), add `VITE_API_URL`.
Note: Vercel's free Hobby plan is for personal, non-commercial use only, so a cafe business should use Render/Netlify/Cloudflare Pages or Vercel Pro.

## 6. Connect frontend and backend

Copy the frontend URL (e.g. `https://cafe-inventory-web.onrender.com`) and set it as `CORS_ORIGINS` on the Render backend
(comma-separate several URLs, no trailing slash). Save – Render redeploys. Open the frontend and log in.
If you change `VITE_API_URL`, redeploy the frontend (Vite bakes it in at build time).

## Free-tier notes

- Render free web services sleep after ~15 min idle; the first request then takes up to about a minute.
- Supabase free projects can pause after a period of inactivity – restore from the Supabase dashboard if that happens.
- Do not use Render's own free Postgres for real data (it expires after 30 days) – that is why Supabase is used.
- Back up regularly: Supabase dashboard > Database > Backups / or `pg_dump` with your connection string.

## Troubleshooting

- **CORS error in browser console** – `CORS_ORIGINS` must exactly equal the frontend URL (https, no trailing slash).
- **Login says wrong password** – check the two `DJANGO_SUPERUSER_*` variables; the user is only created if it does not already exist.
- **DisallowedHost / 400** – set `ALLOWED_HOSTS` to your API hostname (Render's hostname is added automatically).
- **Database connection error** – confirm you used the _session pooler_ string, the right password, and `?sslmode=require`.
- **Admin page** – `https://YOUR-API.onrender.com/admin/` to view or edit data directly.

## API (all need header `Authorization: Token <token>`)

`POST /api/auth/login/` · `GET/POST /api/items/` · `DELETE /api/items/{id}/` · `POST /api/items/{id}/use|count|refill/` · `GET /api/report/?month=YYYY-MM`
"# cafedharabackend" 
