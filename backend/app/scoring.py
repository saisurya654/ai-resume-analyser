from __future__ import annotations

import re
from collections import Counter

from .models import ResumeAnalysisResponse, ResumeFeedback


COMMON_SKILLS = {
    "python",
    "java",
    "javascript",
    "typescript",
    "react",
    "node",
    "fastapi",
    "django",
    "flask",
    "sql",
    "postgresql",
    "mysql",
    "mongodb",
    "aws",
    "docker",
    "kubernetes",
    "nlp",
    "machine learning",
    "deep learning",
    "pandas",
    "numpy",
    "scikit-learn",
    "tensorflow",
    "pytorch",
    "git",
    "rest",
    "api",
    "html",
    "css",
    "tailwind",
    "redis",
}

SECTION_PATTERNS = {
    "contact": r"\b(email|phone|linkedin|github|portfolio)\b",
    "summary": r"\b(summary|profile|objective)\b",
    "skills": r"\b(skills|technical skills|core competencies)\b",
    "experience": r"\b(experience|employment|work history|professional experience)\b",
    "projects": r"\b(projects|project experience)\b",
    "education": r"\b(education|academic background)\b",
    "certifications": r"\b(certifications|licenses)\b",
}

STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "that",
    "this",
    "from",
    "have",
    "using",
    "will",
    "your",
    "about",
    "into",
    "their",
    "role",
    "build",
    "strong",
    "plus",
}


def analyze_resume(resume_text: str, job_description: str | None = None) -> ResumeAnalysisResponse:
    normalized_resume = normalize_text(resume_text)
    normalized_job = normalize_text(job_description or "")

    resume_tokens = tokenize(normalized_resume)
    job_keywords = extract_keywords(normalized_job) if normalized_job else []
    resume_keywords = set(extract_keywords(normalized_resume))

    matched_keywords = sorted(keyword for keyword in job_keywords if keyword in resume_keywords)
    missing_keywords = sorted(keyword for keyword in job_keywords if keyword not in resume_keywords)

    detected_sections = detect_sections(resume_text)
    word_count = len(resume_tokens)
    readability_score = calculate_readability(word_count, resume_text)
    section_score = min(len(detected_sections) / 5, 1.0) * 100
    keyword_score = 100.0 if not job_keywords else (len(matched_keywords) / max(len(job_keywords), 1)) * 100
    formatting_score = score_formatting(resume_text, detected_sections, word_count)
    ats_compatibility = round((keyword_score * 0.45) + (formatting_score * 0.35) + (section_score * 0.20), 2)
    overall_score = round((ats_compatibility * 0.7) + (readability_score * 0.3), 2)

    feedback = [
        ResumeFeedback(
            category="Keyword Match",
            score=round(keyword_score, 2),
            summary=_keyword_summary(keyword_score, matched_keywords, missing_keywords),
            details=[
                f"Matched keywords: {', '.join(matched_keywords[:12]) or 'None detected'}",
                f"Missing keywords: {', '.join(missing_keywords[:12]) or 'No major gaps'}",
            ],
        ),
        ResumeFeedback(
            category="Formatting",
            score=round(formatting_score, 2),
            summary=_formatting_summary(formatting_score),
            details=[
                f"Detected sections: {', '.join(detected_sections) or 'Few standard sections found'}",
                f"Resume length: {word_count} words",
            ],
        ),
        ResumeFeedback(
            category="Readability",
            score=round(readability_score, 2),
            summary=_readability_summary(readability_score),
            details=[
                f"Estimated sentence count: {estimate_sentence_count(resume_text)}",
                f"Average words per sentence: {average_words_per_sentence(resume_text):.1f}",
            ],
        ),
    ]

    suggestions = build_suggestions(
        word_count=word_count,
        detected_sections=detected_sections,
        missing_keywords=missing_keywords,
        readability_score=readability_score,
        formatting_score=formatting_score,
    )

    return ResumeAnalysisResponse(
        overall_score=overall_score,
        extraction_confidence=estimate_extraction_confidence(resume_text),
        matched_keywords=matched_keywords,
        missing_keywords=missing_keywords,
        detected_sections=detected_sections,
        word_count=word_count,
        readability_score=round(readability_score, 2),
        ats_compatibility=round(ats_compatibility, 2),
        feedback=feedback,
        suggestions=suggestions,
        preview_text=resume_text[:1200],
    )


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z0-9\+\#\.]{2,}", text)


def extract_keywords(text: str) -> list[str]:
    if not text:
        return []

    tokens = tokenize(text)
    counts = Counter(token for token in tokens if token not in STOPWORDS and len(token) > 2)
    boosted = set(COMMON_SKILLS.intersection(text.split()))

    keywords = {token for token, count in counts.items() if count >= 1 and token in COMMON_SKILLS}

    multi_word_matches = {
        phrase
        for phrase in COMMON_SKILLS
        if " " in phrase and phrase in text
    }

    final_keywords = sorted(keywords.union(boosted).union(multi_word_matches))
    return final_keywords[:20]


def detect_sections(text: str) -> list[str]:
    lowered = text.lower()
    detected = [name.title() for name, pattern in SECTION_PATTERNS.items() if re.search(pattern, lowered)]
    return detected


def score_formatting(text: str, detected_sections: list[str], word_count: int) -> float:
    line_count = max(len([line for line in text.splitlines() if line.strip()]), 1)
    bullet_lines = sum(1 for line in text.splitlines() if re.match(r"^\s*[-*•]", line))
    bullet_ratio = bullet_lines / line_count

    score = 40.0
    if 250 <= word_count <= 900:
        score += 20
    if len(detected_sections) >= 4:
        score += 20
    if 0.1 <= bullet_ratio <= 0.7:
        score += 20

    return min(score, 100.0)


def calculate_readability(word_count: int, text: str) -> float:
    sentences = max(estimate_sentence_count(text), 1)
    avg_words = word_count / sentences if sentences else word_count
    penalty = max(avg_words - 22, 0) * 2.3
    score = 88 - penalty
    if word_count < 150:
        score -= 12
    elif word_count > 1000:
        score -= 10
    return max(min(score, 100), 35)


def estimate_sentence_count(text: str) -> int:
    return len([part for part in re.split(r"[.!?\n]+", text) if part.strip()])


def average_words_per_sentence(text: str) -> float:
    words = tokenize(normalize_text(text))
    sentences = max(estimate_sentence_count(text), 1)
    return len(words) / sentences


def estimate_extraction_confidence(text: str) -> float:
    if not text:
        return 0.0
    alpha = sum(char.isalpha() for char in text)
    ratio = alpha / max(len(text), 1)
    return round(min(max(ratio * 115, 70), 99), 2)


def build_suggestions(
    *,
    word_count: int,
    detected_sections: list[str],
    missing_keywords: list[str],
    readability_score: float,
    formatting_score: float,
) -> list[str]:
    suggestions: list[str] = []

    if "Skills" not in detected_sections:
        suggestions.append("Add a dedicated Skills section so ATS systems can identify technical keywords faster.")
    if "Experience" not in detected_sections:
        suggestions.append("Include a clear Experience section with role titles, employers, and measurable achievements.")
    if missing_keywords:
        suggestions.append(f"Align the resume more closely with the job description by adding relevant terms like {', '.join(missing_keywords[:5])}.")
    if word_count > 900:
        suggestions.append("Trim older or less relevant details to keep the resume concise and ATS-friendly.")
    if word_count < 250:
        suggestions.append("Expand project and experience bullets with impact metrics to strengthen relevance.")
    if readability_score < 70:
        suggestions.append("Shorten long sentences and use tighter bullet points to improve readability.")
    if formatting_score < 80:
        suggestions.append("Use standard headings and consistent bullet formatting for better ATS compatibility.")

    if not suggestions:
        suggestions.append("The resume is well-structured. Fine-tune keywords per job description for even better ATS performance.")

    return suggestions


def _keyword_summary(score: float, matched_keywords: list[str], missing_keywords: list[str]) -> str:
    if not matched_keywords and missing_keywords:
        return "The resume misses several role-specific keywords from the job description."
    if score >= 80:
        return "The resume aligns strongly with the target role's technical language."
    if score >= 55:
        return "The resume covers many relevant keywords but still has a few important gaps."
    return "Keyword alignment is limited and should be improved for better ATS matching."


def _formatting_summary(score: float) -> str:
    if score >= 85:
        return "The layout appears ATS-friendly with strong structural signals."
    if score >= 65:
        return "The resume structure is usable, but a few formatting improvements would help."
    return "The resume formatting may confuse ATS parsers and should be standardized."


def _readability_summary(score: float) -> str:
    if score >= 85:
        return "The content reads clearly and is easy to scan quickly."
    if score >= 70:
        return "Readability is solid, though some bullets could be tightened."
    return "The content may be too dense or too brief for fast recruiter review."
