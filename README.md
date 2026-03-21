# 🧠 AI-Powered Quiz API

> An interactive educational quiz platform API built with Django REST Framework. Users can register, authenticate via JWT, and generate real-time quizzes on any topic using Google Gemini AI. The system tracks attempts, records individual answers, prevents score tampering, and provides performance analytics.

---

## ✨ Features

- 🔐 JWT Authentication with role-based access (user / admin)
- 🤖 AI-generated quiz questions via Google Gemini
- 📝 Stateful attempt tracking (start → answer → complete)
- 📊 Personal analytics & leaderboard
- 🛡️ Score tamper protection (atomic state machine)
- 📖 Interactive Swagger docs

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Backend | Django + Django REST Framework |
| Database | PostgreSQL |
| Auth | JWT (SimpleJWT) |
| AI | Google Gemini 1.5 Flash |
| Deployment | Render |

---

## ⚡ Local Setup

### Prerequisites
- Python 3.10+
- PostgreSQL running on `localhost:5432`
- Google Gemini API key → [aistudio.google.com](https://aistudio.google.com/app/apikey)

### 1. Clone & Install
```bash
git clone https://github.com/your-username/quiz-api.git
cd quiz-api

python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

pip install -r requirements.txt
```

### 2. Create PostgreSQL Database
```sql
CREATE DATABASE quiz_db;
```

### 3. Configure `.env`
Create a `.env` file in the project root:
```env
SECRET_KEY=your-secure-secret-key-here
DEBUG=True

DB_NAME=quiz_db
DB_USER=postgres
DB_PASSWORD=your_postgres_password
DB_HOST=localhost
DB_PORT=5432

GEMINI_API_KEY=your_gemini_api_key_here
```

### 4. Migrate & Run
```bash
python manage.py migrate
python manage.py createsuperuser   # optional — for Django Admin
python manage.py runserver
```

API live at → **http://127.0.0.1:8000/**  
Swagger docs → **http://127.0.0.1:8000/api/docs/**

---

## 🗄️ Database Schema

```
User ──1:N──► Quiz ──1:N──► Question
  │
  └──1:N──► Attempt ──1:N──► Answer
```

| Model | Key Fields |
|---|---|
| `User` | email, username, role (user/admin) |
| `Quiz` | title, topic, difficulty, status, creator |
| `Question` | text, choices, correct answer, explanation |
| `Attempt` | user, quiz, score, status (in_progress / completed) |
| `Answer` | attempt, question, selected choice, is_correct |

---

## 📡 API Endpoints

### Authentication
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/api/v1/auth/register/` | ❌ | Register + receive JWT tokens |
| POST | `/api/v1/auth/login/` | ❌ | Login + receive JWT tokens |
| POST | `/api/v1/auth/refresh/` | ❌ | Refresh access token |
| POST | `/api/v1/auth/logout/` | ✅ | Logout (blacklists refresh token) |

### Users
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET/PUT/PATCH | `/api/v1/users/me/` | ✅ | View / update own profile |
| POST | `/api/v1/users/me/change-password/` | ✅ | Change password |
| GET | `/api/v1/users/me/attempts/` | ✅ | My attempt history |
| GET | `/api/v1/users/admin/list/` | Admin | List all users |
| GET/PUT | `/api/v1/users/admin/{id}/` | Admin | View / manage any user |

### Quizzes
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/api/v1/quizzes/` | ✅ | List public quizzes |
| POST | `/api/v1/quizzes/` | ✅ | Create quiz — AI generates questions |
| GET | `/api/v1/quizzes/my/` | ✅ | My created quizzes |
| GET | `/api/v1/quizzes/{id}/` | ✅ | View quiz & questions |
| DELETE | `/api/v1/quizzes/{id}/` | Owner/Admin | Delete quiz |
| POST | `/api/v1/quizzes/{id}/regenerate/` | Owner/Admin | Retry failed AI generation |
| POST | `/api/v1/quizzes/{id}/attempts/` | ✅ | Start a new attempt |

### Attempts & Scoring
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/api/v1/attempts/{id}/` | ✅ | Full result breakdown |
| POST | `/api/v1/attempts/{id}/answer/` | ✅ | Submit an answer |
| POST | `/api/v1/attempts/{id}/complete/` | ✅ | Finalize attempt & get score |

### Analytics
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/api/v1/analytics/me/` | ✅ | Personal stats (accuracy, score, attempts) |
| GET | `/api/v1/analytics/leaderboard/` | ✅ | Top 50 users by points |
| GET | `/api/v1/analytics/quizzes/{id}/` | Owner/Admin | Per-quiz analytics |
| GET | `/api/v1/analytics/admin/users/{id}/stats/` | Admin | Any user's stats |

---

## 🎯 Quiz Flow

```
1. Register         →  POST /api/v1/auth/register/
2. Create a quiz    →  POST /api/v1/quizzes/              (AI generates questions)
3. Start attempt    →  POST /api/v1/quizzes/{id}/attempts/
4. Submit answers   →  POST /api/v1/attempts/{id}/answer/ (repeat per question)
5. Complete quiz    →  POST /api/v1/attempts/{id}/complete/
6. View results     →  GET  /api/v1/attempts/{id}/
7. Check stats      →  GET  /api/v1/analytics/me/
```

---

## 🤖 AI Integration

- **Model**: gemini-2.0-flash
- **Auto-triggered** when a quiz is created via `POST /api/v1/quizzes/`
- **Retry logic**: 3 attempts with exponential backoff on failure
- **Structured output**: Gemini is prompted to return strict JSON (question, choices, correct answer, explanation)
- **Failure recovery**: Quiz marked `status=failed` → retry via `POST /api/v1/quizzes/{id}/regenerate/`

---

## 🧠 Key Design Decisions

| Decision | Why |
|---|---|
| **Email-based auth** | More unique and professional than username |
| **State machine on Attempt** | Prevents duplicate submissions & score tampering |
| **Synchronous AI calls** | Simpler than Celery/Redis; fits Gemini free-tier rate limits |
| **JWT + Blacklist** | Stateless auth with real logout support |
| **WhiteNoise for static files** | No need for separate CDN/S3 on free tier |
| **Separate UserStats model** | Avoids expensive aggregations on every analytics request |

---

## 🚧 Challenges Faced


**1. Inconsistent AI Output**  
Gemini occasionally returns malformed JSON or skips fields. Solved with regex-based JSON fence stripping, strict schema validation in serializers, and a 3-attempt retry loop with exponential backoff before marking the quiz as `failed`.




---

## 🚀 Deploy to Render

### 1. Push to GitHub
```bash
git add .
git commit -m "initial commit"
git push origin main
```

### 2. Create a PostgreSQL Database
Render Dashboard → **New → PostgreSQL** → Create (free plan)

### 3. Create a Web Service
Render Dashboard → **New → Web Service** → Connect GitHub repo

| Setting | Value |
|---|---|
| Build Command | `./build.sh` |
| Start Command | `gunicorn quiz_api.wsgi:application --bind 0.0.0.0:$PORT` |

### 4. Set Environment Variables
In the **Environment** tab:

| Key | Value |
|---|---|
| `SECRET_KEY` | Generate: `python -c "import secrets; print(secrets.token_urlsafe(50))"` |
| `DEBUG` | `False` |
| `GEMINI_API_KEY` | Your Gemini key |
| `DATABASE_URL` | Copy from Render PostgreSQL → Connections → Internal URL |

### 5. Deploy
Click **Create Web Service** — Render runs `build.sh` automatically (installs, migrates, collects static). ✅

---

## 📁 Project Structure

```
quiz-api/
├── quiz_api/        # Django settings & root URLs
├── users/           # Auth, JWT, user management
├── quizzes/         # Quiz CRUD + AI generation
├── attempts/        # Attempt tracking & scoring
├── analytics/       # Stats & leaderboard
├── requirements.txt
├── Procfile         # Start command for Render
└── build.sh         # Build script (install + migrate + collectstatic)
```


## Demo / Deployment
- Live Demo:  https://quiz-api-1-iq68.onrender.com
