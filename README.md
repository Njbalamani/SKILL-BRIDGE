# SkillBridge

SkillBridge is an AI-assisted skill development and campus placement platform built with Django and Django REST Framework. It brings student profiles, skill-gap analysis, career roadmaps, assessments, mock interviews, mentorship, job tracking and placement reporting into one role-based workspace.

| Detail | Value |
| --- | --- |
| Repository | `Njbalamani/SKILL-BRIDGE` |
| Application folder | [`Skill-Bridge/`](Skill-Bridge/) |
| Backend | Django 5.2, Django REST Framework, SimpleJWT |
| Database | SQLite for local demo, PostgreSQL for production |
| AI | Google Gemini when configured, deterministic fallback otherwise |
| Tests | 47 passing |
| License | [MIT](LICENSE) |
| Author | N J Bala Manikantan |

## Repository layout

```text
SKILL-BRIDGE/
├── Skill-Bridge/          # Complete Django project and documentation
│   ├── apps/              # Domain applications
│   ├── config/            # Settings, URLs, ASGI, WSGI and Celery
│   ├── docs/              # Setup, architecture, API and user guides
│   ├── static/            # Custom CSS and JavaScript
│   ├── templates/         # Web UI templates
│   ├── manage.py
│   ├── requirements.txt
│   └── README.md
├── README.md              # Repository overview
└── LICENSE                # MIT License
```

## Highlights

- Four role-based portals: student, mentor, placement officer and administrator.
- Skill records, assessments, projects, certifications, goals and learning tasks.
- AI-assisted skill-gap analysis, career roadmaps, resume analysis, interview feedback and practice questions.
- Optional Gemini integration with a labelled rule-based fallback engine.
- Timed assessments with automatic scoring, review history and analytics.
- Interview question bank with mentor verification.
- Internal job and internship tracking with CSV/PDF placement reports.
- JWT-secured REST API with Swagger and OpenAPI schema.
- Responsive interface built with vanilla CSS, Chart.js and GSAP.
- Container-ready deployment with Gunicorn, WhiteNoise, PostgreSQL, Redis and Celery.

## Architecture diagram

```mermaid
flowchart LR
    User[Student Mentor Placement Admin] --> Web[Django Web UI]
    User --> Client[Browser or API Client]
    Client --> API[DRF REST API]
    Web --> Services[Domain Services]
    API --> Services
    Services --> ORM[Django ORM]
    ORM --> DB[(SQLite or PostgreSQL)]
    Services --> AI{AI Enabled}
    AI -->|Configured| Gemini[Google Gemini]
    AI -->|Fallback| Rules[Deterministic Engine]
    Services --> Reports[CSV and PDF Reports]
    Services --> Audit[Audit Trail]
    Web --> Response[HTML Response]
    API --> JSON[JSON Response]
```

## Request flow chart

```mermaid
flowchart TD
    A[Request Received] --> B{Authenticated}
    B -->|No| C[Return 401 or Login Page]
    B -->|Yes| D[Resolve User Role]
    D --> E{Role Allowed}
    E -->|No| F[Return 403]
    E -->|Yes| G[Validate Input]
    G --> H{Valid Input}
    H -->|No| I[Return Field Errors]
    H -->|Yes| J[Run Domain Service]
    J --> K{Save Required}
    K -->|Yes| L[Write to Database]
    K -->|No| M[Prepare Response]
    L --> M
    M --> N[HTML or JSON Response]
```

## AI workflow chart

```mermaid
flowchart TD
    A[Student Input] --> B[Collect Recorded Skills]
    B --> C[Build Analysis Prompt]
    C --> D{Gemini Key Available}
    D -->|Yes| E[Call Gemini API]
    D -->|No| F[Use Rule Based Engine]
    E --> G{Valid JSON}
    G -->|Yes| H[Normalise Result]
    G -->|No| F
    F --> H
    H --> I[Persist Analysis Result]
    I --> J[Show Labelled Engine in UI and API]
```

## Data relationship diagram

```mermaid
erDiagram
    USER ||--o| STUDENT_PROFILE : has
    USER ||--o| MENTOR_PROFILE : has
    USER ||--o| PLACEMENT_PROFILE : has
    STUDENT_PROFILE ||--o{ STUDENT_SKILL : records
    STUDENT_PROFILE ||--o{ CAREER_ROADMAP : owns
    CAREER_ROADMAP ||--o{ ROADMAP_TASK : contains
    STUDENT_PROFILE ||--o{ RESUME_ANALYSIS : generates
    STUDENT_PROFILE ||--o{ SKILL_GAP_ANALYSIS : generates
    STUDENT_PROFILE ||--o{ JOB_APPLICATION : tracks
    MENTOR_PROFILE ||--o{ MENTOR_ASSIGNMENT : guides
    MENTOR_ASSIGNMENT }o--|| STUDENT_PROFILE : assigned_to
    STUDENT_PROFILE ||--o{ INTERVIEW_SESSION : practises
    STUDENT_PROFILE ||--o{ ASSESSMENT_ATTEMPT : takes
```

## Installation requirements

- Python 3.12
- `pip` and `venv`
- SQLite for the quick start; PostgreSQL for production
- Optional Google Gemini API key
- Optional Docker and Docker Compose

## Install and run

Windows PowerShell:

```powershell
git clone https://github.com/Njbalamani/SKILL-BRIDGE.git
cd SKILL-BRIDGE\Skill-Bridge
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```

Linux or macOS:

```bash
git clone https://github.com/Njbalamani/SKILL-BRIDGE.git
cd SKILL-BRIDGE/Skill-Bridge
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```

Open `http://127.0.0.1:8000`.

## Development tooling

```powershell
pip install -r requirements-dev.txt
python -m ruff check .
python -m ruff format --check .
python manage.py check
python manage.py spectacular --validate --fail-on-warn
python manage.py test --noinput
python manage.py collectstatic --noinput
```

## Docker

```powershell
cd SKILL-BRIDGE\Skill-Bridge
copy .env.example .env
docker compose up --build
docker compose exec web python manage.py seed_demo_data
```

The Compose stack starts Django, PostgreSQL, Redis and a Celery worker. Set `DEBUG=False`, a strong `SECRET_KEY` and trusted hosts before exposing it publicly.

## Demo accounts

Seeded by `python manage.py seed_demo_data`. Password for all accounts: `Demo@12345`.

| Role | Email |
| --- | --- |
| Student | `student@skillbridge.local` |
| Mentor | `mentor@skillbridge.local` |
| Placement officer | `placement@skillbridge.local` |
| Administrator | `admin@skillbridge.local` |

Additional student accounts: `ananya@skillbridge.local` and `karthik@skillbridge.local`.

## API

- Swagger UI: `/api/docs/`
- OpenAPI schema: `/api/schema/`
- JWT token: `POST /api/token/`
- JWT refresh: `POST /api/token/refresh/`
- Health check: `GET /healthz/`

Authenticated requests use `Authorization: Bearer <access_token>`.

## Documentation

See the full application README at [`Skill-Bridge/README.md`](Skill-Bridge/README.md), plus `docs/setup.md`, `docs/architecture.md`, `docs/api.md`, `docs/user-guide.md` and `docs/demo-data.md`.

## License

Released under the [MIT License](LICENSE).

Copyright (c) 2026 N J Bala Manikantan.
