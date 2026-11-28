"""Secure resume text extraction and transparent analysis."""

from __future__ import annotations

import io
import os
import re

from django.conf import settings

from .ai import required_skills_for_role

SECTION_PATTERNS = {
    "Contact information": [r"\b(?:email|e-mail|phone|mobile|linkedin|github)\b", r"[\w.+-]+@[\w-]+\.[\w.]+"],
    "Professional summary": [r"professional summary", r"\bsummary\b", r"\bobjective\b", r"profile"],
    "Education": [
        r"\beducation\b",
        r"\buniversity\b",
        r"\bcollege\b",
        r"\bb\.?tech\b",
        r"\bm\.?tech\b",
        r"\bbachelor\b",
        r"\bmaster\b",
    ],
    "Technical skills": [r"technical skills", r"\bskills\b", r"\btechnologies\b", r"\btools\b"],
    "Projects": [r"\bprojects?\b", r"\bportfolio\b"],
    "Experience": [r"\bexperience\b", r"\binternship\b", r"\bemployment\b"],
    "Certifications": [r"\bcertificat", r"\bcourses?\b"],
}

COMMON_TYPOS = {
    "recieve": "receive",
    "seperate": "separate",
    "occured": "occurred",
    "definately": "definitely",
    "responible": "responsible",
    "acheived": "achieved",
}
SKILL_ALIASES = {
    "REST API": ["rest api", "restful", "api development", "django rest framework", "drf"],
    "HTML": ["html", "html5"],
    "CSS": ["css", "css3"],
    "SQL": ["sql", "mysql", "postgresql", "sqlite"],
    "DBMS": ["dbms", "database management"],
    "Data Structures and Algorithms": ["data structures", "algorithms", "dsa"],
    "Machine Learning": ["machine learning", "ml models", "scikit-learn"],
    "CI/CD": ["ci/cd", "github actions", "jenkins"],
    "Git": ["git", "github", "gitlab"],
    "Django": ["django"],
    "Python": ["python"],
    "Java": ["java"],
    "JavaScript": ["javascript", "js"],
    "React": ["react.js", "reactjs", "react"],
    "Docker": ["docker"],
    "Kubernetes": ["kubernetes", "k8s"],
    "AWS": ["aws", "amazon web services"],
    "Linux": ["linux", "ubuntu"],
    "Excel": ["excel"],
    "Pandas": ["pandas"],
    "Communication": ["communication", "stakeholder"],
    "Problem Solving": ["problem solving", "analytical"],
    "Testing": ["unit testing", "pytest", "testing"],
}


class ResumeValidationError(ValueError):
    pass


def validate_resume_upload(uploaded_file) -> None:
    name = (uploaded_file.name or "").strip()
    extension = os.path.splitext(name)[1].lower()
    if extension not in settings.RESUME_ALLOWED_EXTENSIONS:
        raise ResumeValidationError("Only PDF and DOCX resumes are accepted.")
    if uploaded_file.size > settings.RESUME_MAX_BYTES:
        raise ResumeValidationError("Resume must be smaller than 5 MB.")
    head = uploaded_file.read(8)
    uploaded_file.seek(0)
    if extension == ".pdf" and not head.startswith(b"%PDF-"):
        raise ResumeValidationError("The uploaded file is not a valid PDF.")
    if extension == ".docx" and not head.startswith(b"PK"):
        raise ResumeValidationError("The uploaded file is not a valid DOCX document.")


def extract_text(uploaded_file) -> str:
    validate_resume_upload(uploaded_file)
    extension = os.path.splitext(uploaded_file.name)[1].lower()
    try:
        if extension == ".pdf":
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(uploaded_file.read()))
            text = "\n".join((page.extract_text() or "") for page in reader.pages)
        else:
            from docx import Document

            document = Document(io.BytesIO(uploaded_file.read()))
            parts = [p.text for p in document.paragraphs]
            for table in document.tables:
                for row in table.rows:
                    parts.append(" | ".join(cell.text for cell in row.cells))
            text = "\n".join(parts)
    except Exception as exc:
        raise ResumeValidationError(f"Could not read the resume: {exc}") from exc
    if len(text.strip()) < 50:
        raise ResumeValidationError("The resume contains too little readable text to analyse.")
    return text


def detect_skills(text: str, catalogued_skills=None) -> list[str]:
    lowered = text.lower()
    found = []
    for skill_name, aliases in SKILL_ALIASES.items():
        if any(re.search(r"(?<![a-z])" + re.escape(alias) + r"(?![a-z])", lowered) for alias in aliases):
            found.append(skill_name)
    if catalogued_skills:
        for skill in catalogued_skills:
            pattern = r"(?<![a-z])" + re.escape(skill.name.lower()) + r"(?![a-z])"
            if re.search(pattern, lowered) and skill.name not in found:
                found.append(skill.name)
    return sorted(set(found), key=str.lower)


def detect_sections(text: str) -> tuple[list[str], list[str]]:
    lowered = text.lower()
    present, missing = [], []
    for section, patterns in SECTION_PATTERNS.items():
        if any(re.search(pattern, lowered) for pattern in patterns):
            present.append(section)
        else:
            missing.append(section)
    return present, missing


def analyse_resume(text: str, job_role: str = "", job_description: str = "", catalogued_skills=None) -> dict:
    present_sections, missing_sections = detect_sections(text)
    detected = detect_skills(text, catalogued_skills)
    words = re.findall(r"[A-Za-z']+", text)
    word_count = len(words)
    bullet_lines = len(re.findall(r"^[•\-*]\s+\S", text, re.MULTILINE))
    numeric_lines = len(re.findall(r"\d+%|\$\d|\d{4}", text))

    score = 0
    score += 15 if "Contact information" in present_sections else 0
    score += 10 if "Professional summary" in present_sections else 0
    score += 15 if "Education" in present_sections else 0
    score += 15 if "Technical skills" in present_sections else 0
    score += 15 if "Projects" in present_sections else 0
    score += 10 if "Experience" in present_sections else 0
    score += 5 if "Certifications" in present_sections else 0
    score += min(10, len(detected) * 2)
    score += min(5, bullet_lines // 2)
    score = min(100, score)

    typos = [
        f"'{word}' should be '{correct}'"
        for word, correct in COMMON_TYPOS.items()
        if re.search(rf"\b{word}\b", text.lower())
    ]
    if word_count < 250:
        typos.append("Resume is shorter than 250 words; add quantified achievements.")
    if numeric_lines < 3:
        typos.append("Add measurable outcomes (numbers, percentages or dates) to project descriptions.")
    if bullet_lines < 3:
        typos.append("Use bullet points to improve readability.")
    long_lines = [line for line in text.splitlines() if len(line) > 220]
    if long_lines:
        typos.append(f"{len(long_lines)} overlong line(s) detected; split into shorter bullets.")

    expected = required_skills_for_role(job_role) if job_role else {}
    if job_description:
        jd_detected = detect_skills(job_description, catalogued_skills)
        expected = {skill: 2 for skill in jd_detected} or expected
    missing_skills = [skill for skill in expected if skill.lower() not in {s.lower() for s in detected}]
    compatibility = None
    if expected:
        compatibility = round((len(expected) - len(missing_skills)) * 100 / len(expected))

    suggestions = []
    if missing_sections:
        suggestions.append("Add these sections: " + ", ".join(missing_sections) + ".")
    if missing_skills:
        suggestions.append("Include evidence for: " + ", ".join(missing_skills[:8]) + ".")
    suggestions.append("Rewrite project descriptions using action verb + technology + measurable result.")
    if word_count < 250:
        suggestions.append("Expand your resume with 2-3 detailed projects and outcomes.")
    if not detected:
        suggestions.append("Add a dedicated technical skills section with concrete technologies.")

    summary = (
        f"Analysed {word_count} words. {len(present_sections)} of {len(SECTION_PATTERNS)} common sections found; "
        f"{len(detected)} skill(s) detected."
    )
    return {
        "completeness_score": score,
        "compatibility_score": compatibility,
        "detected_skills": detected,
        "missing_skills": missing_skills,
        "missing_sections": missing_sections,
        "suggestions": suggestions,
        "grammar_issues": typos,
        "summary": summary,
        "engine": "fallback",
    }
