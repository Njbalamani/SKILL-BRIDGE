# API

## Base

- Root: `/api/`
- Swagger UI: `/api/docs/`
- OpenAPI schema: `/api/schema/`
- Token: `POST /api/token/`
- Refresh: `POST /api/token/refresh/`

Most endpoints require `Authorization: Bearer <access_token>`. Skill and course list/retrieve are public.

## Response conventions

Successful paginated list:

```json
{
  "success": true,
  "count": 1,
  "next": null,
  "previous": null,
  "results": []
}
```

Error:

```json
{
  "success": false,
  "message": "Request could not be completed.",
  "errors": {},
  "status_code": 400
}
```

## Main resources

| Path | Access | Purpose |
| --- | --- | --- |
| `/api/users/` | Admin | User management |
| `/api/student-profiles/` | Owner/staff | Student profiles |
| `/api/mentor-profiles/` | Owner/staff | Mentor profiles |
| `/api/skills/` | Public read, admin write | Skill catalogue |
| `/api/courses/` | Public read, admin write | Course catalogue |
| `/api/student-skills/` | Student owner | Skill records |
| `/api/career-goals/` | Student owner | Career goals |
| `/api/roadmaps/` | Student owner | Career roadmaps |
| `/api/roadmap-tasks/` | Student owner | Roadmap tasks; `POST .../regenerate/` on a roadmap |
| `/api/resumes/` | Student owner | Resume uploads |
| `/api/jobs/`, `/api/internships/` | Public read, staff write | Opportunities |
| `/api/applications/` | Student owner | Application tracking |
| `/api/assessments/` | Public read; `POST {id}/start/` for students | Assessments |
| `/api/attempts/` | Owner/staff; `POST {id}/submit/` | Attempts and scoring |
| `/api/interview-questions/` | Authenticated | Interview question bank |
| `/api/interview-sessions/` | Student owner; `POST practice/` | Practice feedback |
| `/api/mentor-assignments/` | Mentor/staff | Assignments |
| `/api/placement-eligibility/` | Placement staff | Eligibility records |
| `/api/stats/me/` | Authenticated | Role-specific statistics |
| `/api/stats/admin/` | Admin | Platform statistics |
| `/api/reports/placement/` | Placement staff | Placement statistics; `?export=csv` export |

## AI endpoints

| Method | Path | Payload |
| --- | --- | --- |
| `POST` | `/api/ai/skill-gap/` | `target_role`, optional `domain` |
| `POST` | `/api/ai/roadmap/` | `target_role`, `domain`, `experience_level`, `hours_per_day`, `duration_weeks`, optional `goal` |
| `POST` | `/api/ai/resume/` | multipart `resume`, optional `job_role`, `job_description` |
| `POST` | `/api/ai/interview-feedback/` | `question`, `answer_text`, optional `role` |
| `POST` | `/api/ai/generate-questions/` | `category`, optional `domain`, `role`, `count` |

All AI responses include an `engine` value of `gemini` or `fallback` where a stored analysis is created. Tests disable AI calls to keep results deterministic.
