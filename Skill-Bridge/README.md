# SkillBridge Application

SkillBridge is a production-oriented Django REST Framework application for student skill development, career readiness, assessments, interview practice, mentorship and campus placement management. This directory contains the complete application inside the repository's `Skill-Bridge/` folder.

| Detail | Value |
| --- | --- |
| Project | SkillBridge |
| Framework | Django 5.2 and Django REST Framework |
| Authentication | Session login for web UI, JWT for API |
| Databases | SQLite local demo, PostgreSQL production |
| AI | Google Gemini or deterministic fallback engine |
| Background work | Celery with Redis or memory broker |
| Tests | 47 passing |
| License | [MIT](LICENSE) |
| Maintainer | N J Bala Manikantan |

## Table of contents

1. [Overview](#overview)
2. [Feature matrix](#feature-matrix)
3. [System architecture diagram](#system-architecture-diagram)
4. [Application flow chart](#application-flow-chart)
5. [AI decision flow chart](#ai-decision-flow-chart)
6. [Deployment flow chart](#deployment-flow-chart)
7. [Data model diagram](#data-model-diagram)
8. [Requirements](#requirements)
9. [Installation commands](#installation-commands)
10. [Environment configuration](#environment-configuration)
11. [Verification commands](#verification-commands)
12. [Docker workflow](#docker-workflow)
13. [API reference](#api-reference)
14. [Demo accounts](#demo-accounts)
15. [Repository structure](#repository-structure)
16. [License](#license)

## Overview

SkillBridge gives four user groups a single platform:

- **Students** record skills, analyse gaps, generate roadmaps, upload resumes, take assessments, practise interviews and track opportunities.
- **Mentors** manage assigned students, tasks, feedback and verified interview reviews.
- **Placement officers** manage eligibility, analytics, applications and exports.
- **Administrators** manage users, catalogues, audit activity and platform-wide records.

Dashboard statistics and landing-page headline figures are derived from database records. The sample readiness card is explicitly labelled as a preview and is never presented as a real student outcome.

## Feature matrix

| Domain | Web UI | REST API | Analytics | AI |
| --- | --- | --- | --- | --- |
| Student profile and skills | Yes | Yes | Yes | Skill-gap analysis |
| Career roadmap | Yes | Yes | Progress tracking | Roadmap generation |
| Resume | Yes | Yes | Compatibility scoring | Resume analysis |
| Assessments | Yes | Yes | Attempt analytics | Guided question generation |
| Interviews | Yes | Yes | Performance analytics | Feedback and question generation |
| Mentorship | Yes | Yes | Mentor assignment view | No |
| Opportunities | Yes | Yes | Application status view | No |
| Placement | Yes | Yes | Placement analytics | No |
| Audit and administration | Yes | Yes | Activity log | No |

## System architecture diagram

```mermaid
flowchart LR
    Browser[Browser] --> Web[Django Templates and Views]
    ApiClient[API Client] --> RestAPI[DRF ViewSets]
    Web --> Permissions[Role and Ownership Permissions]
    RestAPI --> Permissions
    Permissions --> Services[Application Services]
    Services --> Models[Django Models]
    Models --> Database[(SQLite or PostgreSQL)]
    Services --> AIEngine[AI Service Layer]
    AIEngine --> Gemini[Google Gemini]
    AIEngine --> Fallback[Rule Based Fallback]
    Services --> Reports[CSV and PDF Exports]
    Services --> Audit[Audit Log]
    Web --> Html[Rendered HTML]
    RestAPI --> Json[JSON Responses]
```

## Application flow chart

```mermaid
flowchart TD
    Start[User Opens SkillBridge] --> Auth{Logged In}
    Auth -->|No| Landing[Marketing Landing Page]
    Landing --> Login[Login or Register]
    Login --> Auth
    Auth -->|Yes| Role[Read User Role]
    Role --> Student[Student Portal]
    Role --> Mentor[Mentor Portal]
    Role --> Placement[Placement Portal]
    Role --> Admin[Admin Portal]
    Student --> Action[Choose Domain Action]
    Mentor --> Action
    Placement --> Action
    Admin --> Action
    Action --> Validate[Validate Form or Payload]
    Validate --> Service[Run Domain Service]
    Service --> Persist[Persist Result]
    Persist --> Render[Render Dashboard or JSON]
```

## AI decision flow chart

```mermaid
flowchart TD
    A[AI Action Requested] --> B[Collect Database Records]
    B --> C[Build Normalised Input]
    C --> D{AI Enabled and Key Present}
    D -->|Yes| E[Call Gemini]
    E --> F{Valid Structured Response}
    F -->|Yes| G[Normalise and Validate Output]
    F -->|No| H[Use Fallback Engine]
    D -->|No| H
    H --> G
    G --> I[Persist Analysis]
    I --> J[Display Engine Label]
```

## Deployment flow chart

```mermaid
flowchart TD
    A[Developer Push] --> B[GitHub Repository]
    B --> C[CI Workflow]
    C --> D[Lint and Format Checks]
    D --> E[Django Checks]
    E --> F[OpenAPI Validation]
    F --> G[Test Suite]
    G --> H{Build Passed}
    H -->|No| I[Fail Pipeline]
    H -->|Yes| J[Docker Image]
    J --> K[PostgreSQL and Redis]
    K --> L[Collect Static Files]
    L --> M[Gunicorn Web Service]
    M --> N[Celery Worker]
    N --> O[Health Check /healthz/]
```

## Data model diagram

```mermaid
erDiagram
    USER ||--o| STUDENT_PROFILE : has
    USER ||--o| MENTOR_PROFILE : has
    USER ||--o| PLACEMENT_OFFICER_PROFILE : has
    STUDENT_PROFILE ||--o{ STUDENT_SKILL : records
    STUDENT_PROFILE ||--o{ PROJECT : owns
    STUDENT_PROFILE ||--o{ CERTIFICATION : owns
    STUDENT_PROFILE ||--o{ CAREER_GOAL : sets
    CAREER_GOAL ||--o| CAREER_ROADMAP : generates
    CAREER_ROADMAP ||--o{ ROADMAP_TASK : contains
    STUDENT_PROFILE ||--o{ RESUME : uploads
    RESUME ||--o{ RESUME_ANALYSIS : produces
    STUDENT_PROFILE ||--o{ SKILL_GAP_ANALYSIS : produces
    STUDENT_PROFILE ||--o{ ASSESSMENT_ATTEMPT : takes
    STUDENT_PROFILE ||--o{ INTERVIEW_SESSION : practises
    MENTOR_PROFILE ||--o{ MENTOR_ASSIGNMENT : guides
    MENTOR_ASSIGNMENT }o--|| STUDENT_PROFILE : assigned_to
    STUDENT_PROFILE ||--o{ JOB_APPLICATION : tracks
    STUDENT_PROFILE ||--o| PLACEMENT_ELIGIBILITY : reviewed_for
```

## Requirements

- Python 3.12
- pip 24 or newer
- Git
- SQLite for local development
- PostgreSQL 14 or newer for production
- Redis 6 or newer for production Celery broker
- Google Gemini API key for live AI features
- Docker 24 and Docker Compose v2 for container deployment

Python packages are pinned in `requirements.txt`. Development tools are pinned in `requirements-dev.txt`.

## Installation commands

Windows PowerShell:

```powershell
cd SKILL-BRIDGE\Skill-Bridge
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```

Linux or macOS:

```bash
cd SKILL-BRIDGE/Skill-Bridge
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```

Open `http://127.0.0.1:8000`.

If PowerShell blocks script activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## Environment configuration

Copy `.env.example` to `.env` and adjust the values you need.

| Variable | Purpose | Local default |
| --- | --- | --- |
| `DEBUG` | Django debug mode | `True` |
| `SECRET_KEY` | Django signing secret | replace locally |
| `ALLOWED_HOSTS` | Comma-separated hosts | `localhost,127.0.0.1,testserver` |
| `DB_ENGINE` | `sqlite` or `postgresql` | `sqlite` |
| `DB_NAME` | PostgreSQL database name | `skillbridge` |
| `DB_USER` | PostgreSQL user | `skillbridge` |
| `DB_PASSWORD` | PostgreSQL password | empty |
| `GEMINI_API_KEY` | Live AI provider key | empty |
| `GEMINI_MODEL` | Gemini model name | `gemini-2.0-flash` |
| `AI_ENABLED` | Enables live AI calls | `False` |
| `REDIS_URL` | Redis connection URL | empty |
| `CELERY_BROKER_URL` | Celery broker | `memory://` |
| `SECURE_SSL_REDIRECT` | Force HTTPS | `False` |
| `SESSION_COOKIE_SECURE` | Secure session cookie | `False` |
| `CSRF_COOKIE_SECURE` | Secure CSRF cookie | `False` |

Set `AI_ENABLED=False` and leave `GEMINI_API_KEY` empty to use the deterministic fallback engine.

## Verification commands

```powershell
pip install -r requirements-dev.txt
python -m ruff check .
python -m ruff format --check .
python manage.py check
python manage.py spectacular --validate --fail-on-warn
python manage.py test --noinput
python manage.py collectstatic --noinput
```

CI runs lint, formatting, Django checks, OpenAPI validation and the test suite on every push and pull request via `.github/workflows/ci.yml`.

## Docker workflow

```powershell
copy .env.example .env
docker compose up --build
docker compose exec web python manage.py seed_demo_data
docker compose ps
curl http://127.0.0.1:8000/healthz/
```

Before public deployment:

1. Set `DEBUG=False`.
2. Generate a strong `SECRET_KEY`.
3. Configure `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` and `CORS_ALLOWED_ORIGINS`.
4. Configure PostgreSQL credentials.
5. Configure HTTPS security variables behind a trusted proxy.
6. Run migrations, collect static files and verify `/healthz/`.

## API reference

| Endpoint | Purpose |
| --- | --- |
| `/api/docs/` | Swagger UI |
| `/api/schema/` | OpenAPI schema |
| `/api/token/` | Obtain JWT access and refresh tokens |
| `/api/token/refresh/` | Refresh JWT access token |
| `/api/stats/me/` | Current user dashboard statistics |
| `/api/ai/skill-gap/` | Skill-gap analysis |
| `/api/ai/roadmap/` | Career roadmap generation |
| `/api/ai/resume/` | Resume analysis |
| `/api/ai/interview-feedback/` | Interview feedback |
| `/api/ai/generate-questions/` | Practice question generation |
| `/api/reports/placement/?export=csv` | Escaped CSV placement export |
| `/healthz/` | Liveness health check |

Authenticated routes use `Authorization: Bearer <access_token>`. List responses use `{success, count, next, previous, results}`. Errors use `{success, message, errors, status_code}`.

## Demo accounts

Seeded by `python manage.py seed_demo_data`. Password for every account: `Demo@12345`.

| Role | Email |
| --- | --- |
| Student | `student@skillbridge.local` |
| Mentor | `mentor@skillbridge.local` |
| Placement officer | `placement@skillbridge.local` |
| Administrator | `admin@skillbridge.local` |
| Student | `ananya@skillbridge.local` |
| Student | `karthik@skillbridge.local` |

## Repository structure

```text
Skill-Bridge/
├── apps/
│   ├── accounts/       # Custom user model and roles
│   ├── api/            # DRF viewsets, serializers and permissions
│   ├── assessments/    # Tests, questions and attempts
│   ├── core/           # Shared models, services, context and errors
│   ├── interviews/     # Question bank and practice sessions
│   ├── mentors/        # Assignments, tasks and feedback
│   ├── opportunities/  # Jobs, internships and applications
│   ├── placements/     # Eligibility, analytics and reports
│   └── students/       # Profiles, skills, roadmaps and resumes
├── config/             # Settings, URLs, ASGI, WSGI and Celery
├── docs/               # Setup, architecture, API and user guides
├── static/             # CSS and JavaScript
├── templates/          # Web UI templates
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── manage.py
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## License

Released under the [MIT License](LICENSE).

Copyright (c) 2026 N J Bala Manikantan.
