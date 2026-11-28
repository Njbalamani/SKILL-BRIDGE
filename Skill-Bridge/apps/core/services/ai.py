"""Role skill taxonomy and transparent AI/fallback recommendation services.

All recommendations are derived from database records. When Gemini is unavailable,
a deterministic rule-based engine produces equivalent structured output and the
result records explicitly state which engine generated it.
"""

from __future__ import annotations

import json
import logging

from django.conf import settings

logger = logging.getLogger(__name__)

LEVEL_ORDER = {"beginner": 1, "intermediate": 2, "advanced": 3, "expert": 4}
LEVEL_LABEL = {v: k for k, v in LEVEL_ORDER.items()}

ROLE_SKILLS = {
    "python developer": {
        "Python": 3,
        "Django": 2,
        "REST API": 2,
        "SQL": 2,
        "Git": 2,
        "Testing": 1,
        "Data Structures and Algorithms": 2,
        "Docker": 1,
    },
    "django developer": {
        "Python": 3,
        "Django": 3,
        "REST API": 3,
        "SQL": 2,
        "Git": 2,
        "Testing": 2,
        "Docker": 1,
        "Celery": 1,
    },
    "full stack developer": {
        "JavaScript": 3,
        "Python": 2,
        "Django": 2,
        "HTML": 2,
        "CSS": 2,
        "SQL": 2,
        "REST API": 3,
        "Git": 2,
        "React": 2,
        "Testing": 1,
    },
    "frontend developer": {
        "HTML": 3,
        "CSS": 3,
        "JavaScript": 3,
        "React": 2,
        "TypeScript": 2,
        "Git": 2,
        "Testing": 1,
        "UI/UX Design": 1,
    },
    "java developer": {
        "Java": 3,
        "Spring Boot": 2,
        "SQL": 2,
        "REST API": 2,
        "Git": 2,
        "Data Structures and Algorithms": 2,
        "Testing": 1,
        "Docker": 1,
    },
    "data analyst": {
        "SQL": 3,
        "Python": 2,
        "Statistics": 2,
        "Excel": 2,
        "Data Visualization": 2,
        "Pandas": 2,
        "Machine Learning": 1,
        "Communication": 2,
    },
    "machine learning engineer": {
        "Python": 3,
        "Machine Learning": 3,
        "Statistics": 2,
        "Pandas": 2,
        "Deep Learning": 2,
        "SQL": 1,
        "Docker": 1,
        "Git": 2,
    },
    "devops engineer": {
        "Linux": 3,
        "Docker": 3,
        "Kubernetes": 2,
        "CI/CD": 3,
        "AWS": 2,
        "Python": 2,
        "Git": 3,
        "Networking": 2,
    },
    "sql developer": {
        "SQL": 3,
        "DBMS": 3,
        "Database Design": 2,
        "MySQL": 2,
        "PostgreSQL": 2,
        "Python": 1,
        "Git": 1,
    },
}
GENERIC_SKILLS = {
    "Communication": 2,
    "Problem Solving": 3,
    "Python": 2,
    "SQL": 2,
    "Git": 2,
    "REST API": 2,
    "Testing": 1,
    "Data Structures and Algorithms": 2,
}

DOMAIN_SKILLS = {
    "web development": ["HTML", "CSS", "JavaScript", "React", "REST API", "Git"],
    "data science": ["Python", "Pandas", "Statistics", "Machine Learning", "SQL"],
    "cloud": ["Linux", "Docker", "Kubernetes", "AWS", "CI/CD"],
    "design": ["UI/UX Design", "Figma", "Communication"],
    "business": ["Communication", "Excel", "Data Visualization", "Problem Solving"],
}

TOPIC_LIBRARY = {
    "Python": [
        "Python syntax, data types and control flow",
        "Functions, modules and error handling",
        "OOP, file I/O and virtual environments",
    ],
    "Django": [
        "Django project structure and ORM",
        "Views, templates and authentication",
        "DRF serializers, viewsets and permissions",
    ],
    "REST API": [
        "HTTP methods and status codes",
        "RESTful resource design",
        "Authentication, pagination and versioning",
    ],
    "SQL": ["SELECT, JOIN and aggregation", "Normalization and indexes", "Window functions and query optimisation"],
    "Git": ["Clone, branch and commit workflow", "Merge requests and conflict resolution", "Rebasing and release tags"],
    "Testing": ["Unit tests and mocking", "Integration tests and fixtures", "Test-driven development"],
    "Data Structures and Algorithms": [
        "Arrays, stacks, queues and linked lists",
        "Trees, graphs and hashing",
        "Sorting, searching and complexity analysis",
    ],
    "JavaScript": ["ES6 syntax and DOM APIs", "Async JavaScript and promises", "Component state and API integration"],
    "HTML": ["Semantic structure and forms", "Accessibility and metadata"],
    "CSS": ["Flexbox and grid layouts", "Responsive design and custom properties"],
    "React": ["Components, props and state", "Hooks and data fetching", "Routing and performance"],
    "Communication": [
        "Structured verbal communication",
        "Writing clear documentation",
        "Presentation and storytelling",
    ],
    "Problem Solving": ["Break down problems", "Pattern recognition", "Complexity trade-offs"],
    "Docker": ["Images and containers", "Dockerfiles and volumes", "Compose and multi-stage builds"],
    "Machine Learning": ["Supervised learning fundamentals", "Feature engineering", "Model evaluation"],
}
GENERIC_TOPICS = ["Core concepts and terminology", "Hands-on guided exercises", "Applied case study"]


def normalise_role(role: str) -> str:
    return " ".join(str(role or "").strip().lower().split())


def required_skills_for_role(target_role: str, domain: str = "") -> dict[str, int]:
    role = normalise_role(target_role)
    if role in ROLE_SKILLS:
        return dict(ROLE_SKILLS[role])
    for known_role, skills in ROLE_SKILLS.items():
        if role and (role in known_role or known_role in role):
            return dict(skills)
    for key, skills in DOMAIN_SKILLS.items():
        if key in normalise_role(domain) or key in role:
            return {skill: 2 for skill in skills}
    return dict(GENERIC_SKILLS)


def required_level_label(level: int) -> str:
    return LEVEL_LABEL.get(level, "intermediate") if isinstance(level, int) else "intermediate"


def current_skill_map(student) -> dict[str, dict]:
    from apps.students.models import SkillAssessmentResult

    if student is None:
        return {}
    result = {}
    for item in student.student_skills.select_related("skill"):
        result[item.skill.name.lower()] = {
            "name": item.skill.name,
            "skill": item.skill.name,
            "score": item.score,
            "level": item.level,
            "source": "self-reported skill record",
            "skill_id": item.skill_id,
        }
    for assessment in (
        SkillAssessmentResult.objects.filter(student=student).select_related("skill").order_by("taken_at")
    ):
        key = assessment.skill.name.lower()
        if key in result:
            result[key]["score"] = round((result[key]["score"] + assessment.score_percent) / 2)
            result[key]["source"] = "self-reported skill + recorded assessment"
            result[key]["assessment_score"] = assessment.score_percent
        else:
            result[key] = {
                "name": assessment.skill.name,
                "skill": assessment.skill.name,
                "score": assessment.score_percent,
                "level": required_level_label(max(1, round(assessment.score_percent / 25))),
                "source": "recorded assessment",
                "assessment_score": assessment.score_percent,
                "skill_id": assessment.skill_id,
            }
    return result


def build_fallback_gap(student, target_role: str, domain: str = "") -> dict:
    required = required_skills_for_role(target_role, domain)
    current = current_skill_map(student)
    missing, weak, present = [], [], []

    for skill_name, needed_level in required.items():
        record = current.get(skill_name.lower())
        if not record:
            missing.append(
                {
                    "skill": skill_name,
                    "required_level": required_level_label(needed_level),
                    "current_level": "not recorded",
                    "impact": "high" if needed_level >= 3 else "medium",
                }
            )
            continue
        score = record["score"]
        entry = {
            "skill": skill_name,
            "required_level": required_level_label(needed_level),
            "current_level": record["level"],
            "score": score,
            "source": record["source"],
        }
        if score < needed_level * 25 - 10:
            entry["impact"] = "high" if needed_level >= 3 else "medium"
            weak.append(entry)
        else:
            present.append(entry)

    coverage = round(len(present) * 100 / len(required)) if required else 0
    readiness = round(sum(min(100, item["score"]) for item in present) / len(required)) if required else 0
    focus = missing + weak
    priorities = [
        {
            "rank": index + 1,
            "skill": item["skill"],
            "reason": (
                "No evidence of this skill in student records"
                if item in missing
                else f"Current level {item.get('current_level')} below role expectation {item['required_level']}"
            ),
            "target_level": item["required_level"],
            "impact": item.get("impact", "medium"),
        }
        for index, item in enumerate(sorted(focus, key=lambda x: (x.get("impact") != "high", x["skill"])))
    ]

    weekly_plan = []
    for week in range(1, min(8, len(focus) or 1) + 1):
        skill = focus[(week - 1) % len(focus)]["skill"] if focus else "General preparation"
        topics = TOPIC_LIBRARY.get(skill, GENERIC_TOPICS)
        weekly_plan.append(
            {
                "week": week,
                "focus_skill": skill,
                "topics": topics[: min(3, len(topics))],
                "assignment": f"Build a small artefact or solve 5 practice problems demonstrating {skill}.",
                "milestone": f"Record a skill assessment or project evidence for {skill}.",
            }
        )

    recommended = []
    from apps.core.models import Course

    for focus_skill in focus[:6]:
        matches = Course.objects.filter(is_active=True, skills__name__iexact=focus_skill["skill"]).distinct()
        if not matches:
            matches = Course.objects.filter(is_active=True, domain__icontains=focus_skill["skill"]).distinct()
        for course in matches[:2]:
            if all(item["id"] != course.id for item in recommended):
                recommended.append(
                    {
                        "id": course.id,
                        "title": course.title,
                        "provider": course.provider,
                        "for_skill": focus_skill["skill"],
                    }
                )

    suggestions = []
    if missing:
        suggestions.append("Build recorded evidence for: " + ", ".join(item["skill"] for item in missing[:6]) + ".")
    if weak:
        suggestions.append(
            "Strengthen: " + ", ".join(item["skill"] for item in weak[:6]) + " through practice and assessment."
        )
    if not recommended:
        suggestions.append(
            "No matching courses are catalogued yet; ask an administrator to add courses for priority skills."
        )
    suggestions.append(
        "Complete a timed assessment after each study block; results are stored in your assessment history."
    )

    return {
        "current_skills": list(current.values()),
        "missing_skills": missing,
        "weak_skills": weak,
        "priorities": priorities,
        "weekly_plan": weekly_plan,
        "recommended_courses": recommended,
        "suggestions": suggestions,
        "readiness_score": min(100, readiness),
        "skill_coverage_percent": coverage,
        "summary": (
            f"Based on {len(current)} recorded skill(s), {len(present)} of {len(required)} "
            f"skills expected for {target_role} meet the expected level."
        ),
        "engine": "fallback",
    }


def _gemini_client():
    if not settings.AI_ENABLED or not settings.GEMINI_API_KEY:
        return None
    try:
        from google import genai

        return genai.Client(api_key=settings.GEMINI_API_KEY)
    except Exception:
        logger.exception("Unable to initialise Gemini client")
        return None


def _gemini_json(prompt: str) -> dict | None:
    client = _gemini_client()
    if client is None:
        return None
    try:
        from google.genai import types

        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2,
                max_output_tokens=4096,
            ),
        )
        text = (response.text or "").strip()
        data = json.loads(text)
        return data if isinstance(data, dict) else None
    except Exception:
        logger.exception("Gemini request failed; using deterministic fallback")
        return None


def generate_gap_analysis(student, target_role: str, domain: str = "") -> dict:
    base = build_fallback_gap(student, target_role, domain)
    if not settings.AI_ENABLED:
        return base
    required = required_skills_for_role(target_role, domain)
    prompt = (
        "You are a career advisor. Return ONLY JSON with keys: suggestions (array of strings), "
        "weekly_plan (array of {week, focus_skill, topics, assignment, milestone}), "
        "priorities (array of {rank, skill, reason, target_level, impact}), summary (string). "
        "Do not invent grades, scores or credentials. Use only the data below.\n"
        f"Target role: {target_role}\nExpected skill levels: {json.dumps(required)}\n"
        f"Recorded skills: {json.dumps(base['current_skills'])}\n"
        f"Missing: {json.dumps(base['missing_skills'])}\nWeak: {json.dumps(base['weak_skills'])}\n"
        f"Hours/domain context: {domain or 'not specified'}"
    )
    ai = _gemini_json(prompt)
    if not ai:
        return base
    merged = dict(base)
    for key in ("suggestions", "weekly_plan", "priorities", "summary"):
        value = ai.get(key)
        if isinstance(value, list) and key != "summary" and value:
            merged[key] = value
        elif isinstance(value, str) and key == "summary" and value.strip():
            merged["summary"] = value.strip()
    merged["engine"] = "gemini"
    merged["ai_note"] = "Narrative guidance generated by Google Gemini; scores derived from database records."
    return merged


def generate_roadmap(
    student, domain: str, target_role: str, experience: str, hours: int, weeks: int, goal=None
) -> dict:
    try:
        weeks = int(weeks)
    except (TypeError, ValueError):
        weeks = 8
    weeks = max(1, weeks)
    gap = build_fallback_gap(student, target_role, domain)
    focus = [item["skill"] for item in gap["priorities"][:6]] or list(required_skills_for_role(target_role, domain))[:6]
    tasks = []
    for week in range(1, weeks + 1):
        skill = focus[(week - 1) % len(focus)]
        topics = TOPIC_LIBRARY.get(skill, GENERIC_TOPICS)
        tasks.append(
            {
                "week": week,
                "title": f"Week {week}: {skill} fundamentals",
                "description": f"Study {topics[0]}. Practise for about {hours} hours this week.",
                "category": "technical",
            }
        )
        tasks.append(
            {
                "week": week,
                "title": f"Week {week}: {skill} practice assignment",
                "description": f"Complete exercises on {topics[min(1, len(topics) - 1)]} and record your solution.",
                "category": "practical",
            }
        )
        if week % 2 == 0:
            tasks.append(
                {
                    "week": week,
                    "title": f"Week {week}: mini project using {skill}",
                    "description": f"Ship a small project that demonstrates {skill} and add it to your portfolio.",
                    "category": "project",
                }
            )
        if week % 3 == 0:
            tasks.append(
                {
                    "week": week,
                    "title": f"Week {week}: interview preparation",
                    "description": f"Practise 5 questions about {skill} and review sample answers.",
                    "category": "interview",
                }
            )
        if week in {1, weeks}:
            tasks.append(
                {
                    "week": week,
                    "title": f"Week {week}: milestone review",
                    "description": "Update skills, complete a timed assessment and review progress with your mentor.",
                    "category": "milestone",
                }
            )

    summary = (
        f"{weeks}-week {target_role} plan at {hours} hour(s)/day for a {experience} learner. "
        f"Priority areas: {', '.join(focus[:4])}."
    )
    engine = "fallback"
    if settings.AI_ENABLED:
        prompt = (
            "Return ONLY JSON with keys summary (string) and tasks (array of "
            "{week, title, description, category}). category must be one of technical, practical, "
            "project, interview, milestone. Do not invent scores or credentials.\n"
            f"Domain: {domain}; role: {target_role}; experience: {experience}; "
            f"hours/day: {hours}; weeks: {weeks}; focus skills: {json.dumps(focus)}"
        )
        ai = _gemini_json(prompt)
        if ai and isinstance(ai.get("tasks"), list) and ai["tasks"]:
            valid_categories = {"technical", "practical", "project", "interview", "milestone"}
            cleaned = []
            for item in ai["tasks"]:
                if not isinstance(item, dict) or not item.get("title"):
                    continue
                try:
                    week = max(1, min(weeks, int(item.get("week", 1))))
                except (TypeError, ValueError):
                    week = 1
                cleaned.append(
                    {
                        "week": week,
                        "title": str(item["title"])[:200],
                        "description": str(item.get("description", ""))[:1000],
                        "category": item.get("category") if item.get("category") in valid_categories else "technical",
                    }
                )
            if cleaned:
                tasks = cleaned
                engine = "gemini"
                summary = str(ai.get("summary") or summary)[:1000]

    return {"tasks": tasks, "summary": summary, "engine": engine}


PRACTICE_QUESTIONS = {
    "technical": [
        "Explain the difference between a list and a tuple in Python, and when you would use each.",
        "How would you design a REST API endpoint for managing student records?",
        "What is an index in a relational database and how does it affect query performance?",
        "Describe a difficult bug you debugged and the steps you took to isolate it.",
    ],
    "hr": [
        "Tell me about yourself and why you are interested in this role.",
        "Describe a situation where you had to work with a difficult team member.",
        "What are your greatest strengths and one area you are actively improving?",
        "Why should we hire you for this position?",
    ],
    "domain": [
        "How would you approach learning a new technology for a production project?",
        "Explain a project you built and the trade-offs you made in its design.",
        "How do you measure the success of a data-driven initiative?",
    ],
}


def generate_practice_questions(category: str, domain: str = "", role: str = "", count: int = 3) -> list[dict]:
    category = str(category or "")
    domain = str(domain or "")
    role = str(role or "")
    try:
        count = int(count)
    except (TypeError, ValueError):
        count = 3
    count = max(1, min(5, count))
    fallback = PRACTICE_QUESTIONS.get(category, PRACTICE_QUESTIONS["technical"])
    questions = [
        {
            "question": item,
            "category": category,
            "domain": domain,
            "role": role,
            "difficulty": "medium",
            "sample_answer": "",
            "tips": "Use a structured response with context, action and outcome.",
            "engine": "fallback",
        }
        for item in fallback[:count]
    ]
    if settings.AI_ENABLED:
        prompt = (
            "Return ONLY JSON with key questions: array of objects with keys question, sample_answer, tips, difficulty. "
            "Generate interview practice questions, do not invent facts about any candidate.\n"
            f"Category: {category}; domain: {domain or 'general'}; role: {role or 'general'}; count: {count}"
        )
        ai = _gemini_json(prompt)
        if ai and isinstance(ai.get("questions"), list):
            generated = []
            for item in ai["questions"][:count]:
                if isinstance(item, dict) and item.get("question"):
                    generated.append(
                        {
                            "question": str(item["question"])[:1000],
                            "category": category,
                            "domain": domain,
                            "role": role,
                            "difficulty": item.get("difficulty")
                            if item.get("difficulty") in {"easy", "medium", "hard"}
                            else "medium",
                            "sample_answer": str(item.get("sample_answer", ""))[:4000],
                            "tips": str(item.get("tips", ""))[:1000],
                            "engine": "gemini",
                        }
                    )
            if generated:
                return generated
    return questions


def generate_interview_feedback(question: str, answer: str, role: str = "") -> dict:
    question = str(question or "")
    answer = str(answer or "")
    role = str(role or "")
    words = [w for w in answer.split() if w.strip()]
    word_count = len(words)
    sentences = [s for s in answer.split(".") if s.strip()]
    structure_score = min(25, 10 + len(sentences) * 3)
    detail_score = min(35, round(word_count / 3))
    relevance_terms = [t for t in (role or "").lower().split() if len(t) > 2 and t in answer.lower()]
    relevance_score = min(20, len(relevance_terms) * 5)
    clarity_score = 20 if word_count >= 40 else max(0, round(word_count / 2))
    numeric_score = min(100, structure_score + detail_score + relevance_score + clarity_score)
    feedback = {
        "score": numeric_score,
        "strengths": [],
        "improvements": [],
        "suggested_answer_outline": [
            "Context: briefly describe the situation or concept.",
            "Action: explain the specific steps you took or would take.",
            "Result: state the outcome and what you learned.",
        ],
        "engine": "fallback",
        "note": "Automatically generated heuristic feedback; not a recruiter evaluation.",
    }
    if word_count >= 60:
        feedback["strengths"].append("Answer has sufficient detail to demonstrate understanding.")
    if len(sentences) >= 3:
        feedback["strengths"].append("Response is structured across multiple points.")
    if relevance_terms:
        feedback["strengths"].append("Response references role-specific concepts.")
    if word_count < 40:
        feedback["improvements"].append("Expand to at least 60 words with a concrete example.")
    if len(sentences) < 3:
        feedback["improvements"].append("Use a clear situation-action-result structure.")
    if not relevance_terms and role:
        feedback["improvements"].append(f"Include concepts relevant to {role}.")
    feedback["improvements"].append("Review the sample answer and compare terminology and depth.")

    if settings.AI_ENABLED:
        prompt = (
            "Return ONLY JSON with keys score (integer 0-100), strengths (array of strings), "
            "improvements (array of strings). Be constructive and do not invent facts about the candidate.\n"
            f"Question: {question}\nAnswer: {answer[:4000]}\nRole context: {role}"
        )
        ai = _gemini_json(prompt)
        if ai and isinstance(ai.get("score"), int) and 0 <= ai["score"] <= 100:
            feedback.update(
                {
                    "score": ai["score"],
                    "strengths": ai.get("strengths")
                    if isinstance(ai.get("strengths"), list)
                    else feedback["strengths"],
                    "improvements": ai.get("improvements")
                    if isinstance(ai.get("improvements"), list)
                    else feedback["improvements"],
                    "engine": "gemini",
                    "note": "AI-generated practice feedback; not a recruiter evaluation.",
                }
            )
    return feedback
