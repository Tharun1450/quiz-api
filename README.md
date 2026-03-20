# AI-Powered Quiz API

A comprehensive **REST API** for a quiz application built with **Django**, **Django REST Framework**, and **PostgreSQL**. Features AI-powered quiz generation via **Google Gemini**, JWT authentication, role-based permissions, analytics, and Swagger documentation.

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- PostgreSQL (running locally)
- Google Gemini API Key (free at [aistudio.google.com](https://aistudio.google.com/app/apikey))

### 1. Clone & Setup Virtual Environment
```bash
cd "d:\clg projects\empty"
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac
pip install -r requirements.txt
```

### 2. Configure Environment
```bash
copy .env.example .env
```
Edit `.env` and fill in your values:
```env
SECRET_KEY=your-secret-key
DB_NAME=quiz_db
DB_USER=postgres
DB_PASSWORD=your_postgres_password
DB_HOST=localhost
DB_PORT=5432
GEMINI_API_KEY=your_gemini_api_key_here
```

### 3. Create PostgreSQL Database
```sql
-- Run in psql or pgAdmin
CREATE DATABASE quiz_db;
```

### 4. Run Migrations
```bash
python manage.py migrate
```

### 5. Create Superuser (for admin panel)
```bash
python manage.py createsuperuser
```
> Use email as username. This user gets `role=admin` automatically.

### 6. Start Server
```bash
python manage.py runserver
```

API is now live at: **http://127.0.0.1:8000/**

---

## 📖 API Documentation

- **Swagger UI**: http://127.0.0.1:8000/api/docs/
- **ReDoc**: http://127.0.0.1:8000/api/redoc/
- **Django Admin**: http://127.0.0.1:8000/admin/

---

## 📡 API Endpoints

### Authentication (`/api/v1/auth/`)
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/api/v1/auth/register/` | None | Register new user, returns JWT tokens |
| POST | `/api/v1/auth/login/` | None | Login, returns access + refresh tokens |
| POST | `/api/v1/auth/refresh/` | None | Refresh access token |
| POST | `/api/v1/auth/logout/` | JWT | Blacklist refresh token |

### Users (`/api/v1/users/`)
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/api/v1/users/me/` | JWT | Get own profile |
| PUT/PATCH | `/api/v1/users/me/` | JWT | Update own profile |
| POST | `/api/v1/users/me/change-password/` | JWT | Change password |
| GET | `/api/v1/users/me/attempts/` | JWT | My attempt history |
| GET | `/api/v1/users/admin/list/` | Admin | List all users |
| GET/PUT | `/api/v1/users/admin/{id}/` | Admin | View/update any user |

### Quizzes (`/api/v1/quizzes/`)
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/api/v1/quizzes/` | Optional | List public ready quizzes (filterable) |
| POST | `/api/v1/quizzes/` | JWT | Create quiz + trigger AI generation |
| GET | `/api/v1/quizzes/my/` | JWT | My created quizzes |
| GET | `/api/v1/quizzes/{id}/` | Optional | Quiz detail with questions |
| PUT/PATCH | `/api/v1/quizzes/{id}/` | Owner/Admin | Update quiz metadata |
| DELETE | `/api/v1/quizzes/{id}/` | Owner/Admin | Delete quiz |
| POST | `/api/v1/quizzes/{id}/regenerate/` | Owner/Admin | Retry failed AI generation |
| POST | `/api/v1/quizzes/{id}/attempts/` | JWT | Start a quiz attempt |
| GET | `/api/v1/quizzes/admin/` | Admin | List all quizzes |

### Attempts (`/api/v1/attempts/`)
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/api/v1/attempts/{id}/` | Owner/Admin | Full attempt result breakdown |
| POST | `/api/v1/attempts/{id}/answer/` | JWT | Submit answer for a question |
| POST | `/api/v1/attempts/{id}/complete/` | JWT | Complete attempt, get final score |

### Analytics (`/api/v1/analytics/`)
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/api/v1/analytics/me/` | JWT | Personal stats (attempts, accuracy, points) |
| GET | `/api/v1/analytics/leaderboard/` | JWT | Top 50 users by total points (cached 10 min) |
| GET | `/api/v1/analytics/quizzes/{id}/` | Owner/Admin | Per-quiz analytics |
| GET | `/api/v1/analytics/admin/users/{id}/stats/` | Admin | Any user's stats |

---

## 🗄️ Database Schema

```
CustomUser (1) ──── (M) Quiz              [creator]
CustomUser (1) ──── (M) QuizAttempt       [user]
CustomUser (1) ──── (1) UserStats         [user]

Quiz (1) ──── (M) Question
Quiz (1) ──── (M) QuizAttempt

Question (1) ──── (M) Choice
Question (1) ──── (M) AttemptAnswer

QuizAttempt (1) ──── (M) AttemptAnswer
AttemptAnswer  (M) ──── (1) Choice        [selected_choice]
```

### Key Models
| Model | Key Fields |
|-------|-----------|
| `CustomUser` | email (unique login), username, role (user/admin) |
| `Quiz` | topic, difficulty, question_count, status (draft/generating/ready/failed) |
| `Question` | text, question_type (mcq/true_false), points, explanation |
| `Choice` | text, is_correct |
| `QuizAttempt` | status, score, total_points, correct_answers, time_taken_seconds |
| `AttemptAnswer` | selected_choice, is_correct, points_earned |
| `UserStats` | total_attempts, avg_score_percentage, best_score_percentage, accuracy |

---

## 🤖 AI Integration (Google Gemini)

- **Model**: `gemini-1.5-flash` (free tier — 15 requests/min, 1500/day)
- **Trigger**: Automatically called when `POST /api/v1/quizzes/` is called
- **Retry Logic**: 3 attempts with exponential backoff on failure
- **Validation**: AI output is parsed and validated (exactly 1 correct choice per question)
- **Failure Handling**: Quiz is marked `status=failed` with `error_message`; retry via `POST /api/v1/quizzes/{id}/regenerate/`

### Request Body for Quiz Creation
```json
{
  "title": "Python Basics",
  "topic": "Python programming",
  "difficulty": "easy",
  "question_count": 5,
  "is_public": true,
  "time_limit_minutes": 10
}
```

---

## 🔐 Authentication Flow

1. Register: `POST /api/v1/auth/register/` → get `access` + `refresh` tokens
2. Use `access` token in header: `Authorization: Bearer <access_token>`
3. Access token expires in **1 hour**; use refresh token to renew
4. Logout blacklists the refresh token (requires `rest_framework_simplejwt.token_blacklist` in INSTALLED_APPS)

---

## 📊 Quiz Flow (Step by Step)

```
1. POST /api/v1/auth/register/         → Get tokens
2. POST /api/v1/quizzes/               → Create quiz (AI generates questions)
3. GET  /api/v1/quizzes/{id}/          → View quiz + questions (no correct answers shown)
4. POST /api/v1/quizzes/{id}/attempts/ → Start attempt → get attempt_id + all questions
5. POST /api/v1/attempts/{id}/answer/  → Submit answer per question (can update before completing)
6. POST /api/v1/attempts/{id}/complete/→ Get final score + percentage
7. GET  /api/v1/attempts/{id}/         → Full breakdown with correct answers + explanations
8. GET  /api/v1/analytics/me/          → View personal stats
```

---

## ⚡ Performance Considerations

| Feature | Implementation |
|---------|---------------|
| Caching | Public quiz list (5 min), leaderboard (10 min) via Django local-mem cache |
| Query Optimization | `select_related` / `prefetch_related` on all list/detail views |
| Pagination | 20 items per page on all list endpoints |
| Bulk Inserts | Questions and choices saved with `bulk_create` (single DB round-trip) |
| DB Indexes | On `status`, `is_public`, `topic`, `creator`, `user` fields |
| Throttling | 50/hour anon, 500/hour authenticated |

---

## 🏗️ Project Structure

```
quiz_api/               # Django project settings
├── settings.py         # All configuration
└── urls.py             # Root URL config + Swagger

users/                  # Custom user model + auth
├── models.py           # CustomUser (email-based)
├── serializers.py      # Register, profile, password change
├── views.py            # Auth, profile, admin user mgmt
├── permissions.py      # IsAdmin, IsOwnerOrAdmin
└── urls/               # auth.py + users.py

quizzes/                # Quiz lifecycle + AI generation
├── models.py           # Quiz, Question, Choice
├── ai_service.py       # GeminiQuizGenerator (retry logic)
├── serializers.py      # Create, list, detail, update
└── views.py            # CRUD + AI trigger + regenerate

attempts/               # Quiz attempt tracking
├── models.py           # QuizAttempt, AttemptAnswer
├── serializers.py      # Submit, complete, results
└── views.py            # Start, answer, complete, history

analytics/              # Stats + leaderboard
├── models.py           # UserStats (OneToOne)
├── serializers.py      # Stats, leaderboard, quiz analytics
└── views.py            # Stats, leaderboard (cached), per-quiz analytics
```

---

## 🛠️ Design Decisions

| Decision | Rationale |
|----------|-----------|
| **Email-based auth** | More professional and unique identifier than username |
| **Per-question answers** | Frontend flexibility — submit as you go, change before completion |
| **Status field on Quiz** | Allows polling, retry, and failure recovery for AI generation |
| **Synchronous AI calls** | Simpler than async/Celery; works with free Gemini tier rate limits |
| **`is_correct` hidden** | Not returned during active quiz; only shown after `complete` |
| **JWT + Blacklist** | Secure stateless auth with real logout support |
| **UserStats as separate model** | Avoid expensive aggregation queries on every analytics request |

---

## 🔧 Challenges & Solutions

| Challenge | Solution |
|-----------|----------|
| AI returns inconsistent JSON | Regex-based code fence stripping + strict validation with retry |
| Correct answers exposure | Separate serializers: `ChoiceSerializer` (no `is_correct`) vs `ChoiceWithAnswerSerializer` |
| Performance on list views | `select_related` + `prefetch_related` + caching |
| Stats staying consistent | Stats updated atomically on attempt completion |
#   q u i z - a p i  
 