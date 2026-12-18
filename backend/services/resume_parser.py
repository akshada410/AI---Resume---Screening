"""
backend/services/resume_parser.py
------------------------------------------------------------------------
Extracts raw text and structured fields (name, email, phone, skills,
experience years, education, project count) from an uploaded PDF or
DOCX resume file.
------------------------------------------------------------------------
"""

import os
import re

import pdfplumber
from PyPDF2 import PdfReader
from docx import Document
import phonenumbers

# A reasonably broad, flat skill vocabulary for keyword matching.
# In a production system this would live in the DB / be configurable
# per job; kept as a module constant here to stay dependency-free.
KNOWN_SKILLS = [
    "python", "java", "c++", "c#", "javascript", "typescript", "go", "rust",
    "html", "css", "react", "vue", "angular", "node.js", "django", "flask",
    "fastapi", "spring boot", "sql", "postgresql", "mysql", "mongodb",
    "redis", "docker", "kubernetes", "aws", "azure", "gcp", "git",
    "machine learning", "deep learning", "tensorflow", "pytorch",
    "pandas", "numpy", "scikit-learn", "nlp", "computer vision",
    "data structures", "algorithms", "system design", "rest api",
    "graphql", "linux", "bash", "excel", "power bi", "tableau",
    "project management", "agile", "scrum", "communication", "leadership",
]

EMAIL_REGEX = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
EXPERIENCE_REGEX = re.compile(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years|yrs)\b", re.IGNORECASE)
EDUCATION_KEYWORDS = ["bachelor", "b.tech", "b.e", "master", "m.tech", "mba", "phd", "diploma", "b.sc", "m.sc"]
PROJECT_HEADING_REGEX = re.compile(r"^\s*(projects?)\s*:?\s*$", re.IGNORECASE | re.MULTILINE)


def extract_text(file_path: str) -> str:
    """Extract raw text from a PDF or DOCX resume."""
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".pdf":
        return _extract_pdf_text(file_path)
    elif ext == ".docx":
        return _extract_docx_text(file_path)
    else:
        raise ValueError(f"Unsupported resume file type: {ext}")


def _extract_pdf_text(file_path: str) -> str:
    text_chunks = []
    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text() or ""
                text_chunks.append(page_text)
    except Exception:
        # Fallback to PyPDF2 if pdfplumber chokes on a malformed PDF
        reader = PdfReader(file_path)
        for page in reader.pages:
            text_chunks.append(page.extract_text() or "")

    return "\n".join(text_chunks)


def _extract_docx_text(file_path: str) -> str:
    doc = Document(file_path)
    paragraphs = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                paragraphs.append(cell.text)
    return "\n".join(paragraphs)


def extract_email(text: str) -> str:
    match = EMAIL_REGEX.search(text)
    return match.group(0) if match else ""


def extract_phone(text: str) -> str:
    for match in phonenumbers.PhoneNumberMatcher(text, "IN"):
        return phonenumbers.format_number(match.number, phonenumbers.PhoneNumberFormat.E164)
    # Fallback: naive digit-sequence match for numbers without country code
    digits = re.search(r"(\+?\d[\d\-\s]{8,14}\d)", text)
    return digits.group(0).strip() if digits else ""


def extract_name(text: str) -> str:
    """Best-effort guess: first non-empty line that looks like a name."""
    for line in text.splitlines():
        line = line.strip()
        if not line or "@" in line or any(ch.isdigit() for ch in line):
            continue
        words = line.split()
        if 1 <= len(words) <= 4 and all(w.replace(".", "").isalpha() for w in words):
            return line.title()
    return "Unknown Candidate"


def extract_skills(text: str) -> list:
    lower_text = text.lower()
    return [skill for skill in KNOWN_SKILLS if skill in lower_text]


def extract_experience_years(text: str) -> float:
    matches = EXPERIENCE_REGEX.findall(text)
    if not matches:
        return 0.0
    return max(float(m) for m in matches)


def extract_education(text: str) -> str:
    lower_text = text.lower()
    found = [kw for kw in EDUCATION_KEYWORDS if kw in lower_text]
    return ", ".join(sorted(set(found))).title() if found else "Not specified"


def extract_project_count(text: str) -> int:
    if not PROJECT_HEADING_REGEX.search(text):
        return 0
    # Rough heuristic: count bullet-style lines after a "Projects" heading
    section = text[PROJECT_HEADING_REGEX.search(text).end():]
    bullets = re.findall(r"^\s*[-•*]\s+\S", section, re.MULTILINE)
    return len(bullets) if bullets else (1 if section.strip() else 0)


def parse_resume(file_path: str) -> dict:
    """
    Full parse pipeline. Returns a dict ready to populate a Candidate
    row.
    """
    text = extract_text(file_path)
    return {
        "raw_text": text,
        "name": extract_name(text),
        "email": extract_email(text),
        "phone": extract_phone(text),
        "skills": extract_skills(text),
        "total_experience_years": extract_experience_years(text),
        "education": extract_education(text),
        "projects_count": extract_project_count(text),
    }
