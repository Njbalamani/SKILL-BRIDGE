# Architecture

## Modules

| App | Responsibility |
| --- | --- |
| `apps.accounts` | Custom user, roles and profile signals |
| `apps.core` | Skills, courses, enrolments, notifications, audit logs, settings, services and admin portal |
| `apps.students` | Student profiles, skills, goals, projects, resumes, analyses and roadmaps |
| `apps.opportunities` | Jobs, internships, saved opportunities and application tracking |
| `apps.assessments` | Question bank, timed attempts and scoring |
| `apps.interviews` | Question bank, practice sessions and feedback |
| `apps.mentors` | Assignments, tasks, feedback and sessions |
| `apps.placements` | Eligibility, reports and placement analytics |
| `apps.api` | Serializers, viewsets, permissions, AI endpoints and stats endpoints |

## Request flow

```mermaid
flowchart LR
    Browser --> DjangoViews
    Browser --> APIClient
    DjangoViews --> Services
    APIClient --> ViewSets
    ViewSets --> Services
    Services --> Database[(Database)]
    Services --> Gemini[Google Gemini optional]
    Services --> Fallback[Rule-based fallback]
    Database --> Analytics[Analytics]
    Analytics --> Dashboards
    Analytics --> APIStats
```

## Role model

`accounts.User` uses `email` as `USERNAME_FIELD` and a `role` field with `student`, `mentor`, `placement` and `admin` values. Signals create the matching profile after user creation. Permissions are enforced in web decorators and DRF permission classes.

## AI flow

```mermaid
flowchart TD
    Input[Student records or uploaded resume] --> Builder[Deterministic builder]
    Builder --> Scores[Scores from database]
    Builder --> Prompt[Prompt context]
    Prompt --> Enabled{AI enabled and key present?}
    Enabled -- yes --> Gemini[Gemini JSON response]
    Enabled -- no --> Fallback[Fallback narrative]
    Gemini --> Merge[Merge narrative with database scores]
    Fallback --> Merge
    Scores --> Merge
    Merge --> Result[Stored analysis]
```

Scores, eligibility, readiness and dashboard metrics always come from database records. Gemini only supplies narrative guidance, weekly plans, suggestions and feedback text.

## Data integrity

- Student-owned API querysets are scoped by profile.
- Ownership permissions handle direct student, user and roadmap-owned records.
- `mentor_verified` can only be changed by mentors.
- Duplicate applications are rejected.
- Resume uploads are limited to `.pdf`/`.docx` and 5 MB.
- Audit logs record significant actions.
- API exceptions use a consistent envelope.

## Deployment

Gunicorn serves WSGI; Whitenoise serves static files. Docker Compose adds PostgreSQL, Redis and Celery. Configure HTTPS via `SECURE_SSL_REDIRECT` and `SECURE_HSTS_SECONDS` behind a trusted proxy.
