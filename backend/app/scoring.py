from __future__ import annotations

import re
from collections import Counter

from .models import ResumeAnalysisResponse, ResumeFeedback, ScoreBreakdownItem


SKILL_ALIASES = {
    "python": {"python"},
    "java": {"java"},
    "javascript": {"javascript", "js"},
    "typescript": {"typescript", "ts"},
    "react": {"react", "reactjs", "react.js"},
    "node.js": {"node", "nodejs", "node.js"},
    "fastapi": {"fastapi"},
    "django": {"django"},
    "flask": {"flask"},
    "sql": {"sql"},
    "postgresql": {"postgresql", "postgres", "postgre"},
    "mysql": {"mysql"},
    "mongodb": {"mongodb", "mongo"},
    "aws": {"aws", "amazon web services"},
    "docker": {"docker"},
    "kubernetes": {"kubernetes", "k8s"},
    "nlp": {"nlp", "natural language processing"},
    "machine learning": {"machine learning", "ml"},
    "deep learning": {"deep learning"},
    "pandas": {"pandas"},
    "numpy": {"numpy"},
    "scikit-learn": {"scikit-learn", "sklearn"},
    "tensorflow": {"tensorflow"},
    "pytorch": {"pytorch"},
    "git": {"git", "github", "gitlab"},
    "rest api": {"rest", "restful", "rest api", "api"},
    "html": {"html", "html5"},
    "css": {"css", "css3"},
    "tailwind": {"tailwind", "tailwindcss"},
    "redis": {"redis"},
}

COMMON_SKILLS = set(SKILL_ALIASES)

SECTION_PATTERNS = {
    "contact": r"\b(email|phone|linkedin|github|portfolio)\b",
    "summary": r"\b(summary|profile|objective|professional summary)\b",
    "skills": r"\b(skills|technical skills|core competencies|tech stack)\b",
    "experience": r"\b(experience|employment|work history|professional experience)\b",
    "projects": r"\b(projects|project experience|key projects)\b",
    "education": r"\b(education|academic background)\b",
    "certifications": r"\b(certifications|licenses|certificates)\b",
}

ACTION_VERBS = {
    "built",
    "created",
    "designed",
    "developed",
    "implemented",
    "improved",
    "launched",
    "led",
    "managed",
    "optimized",
    "reduced",
    "scaled",
    "shipped",
    "streamlined",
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
    "years",
    "year",
    "ability",
    "required",
    "preferred",
    "candidate",
    "team",
    "teams",
    "work",
    "working",
    "experience",
    "responsible",
}


def analyze_resume(resume_text: str, job_description: str | None = None) -> ResumeAnalysisResponse:
    normalized_resume = normalize_text(resume_text)
    normalized_job = normalize_text(job_description or "")

    resume_tokens = tokenize(normalized_resume)
    word_count = len(resume_tokens)
    detected_sections = detect_sections(resume_text)

    job_keywords = extract_keywords(normalized_job) if normalized_job else []
    resume_keywords = extract_keywords(normalized_resume)
    resume_keyword_set = set(resume_keywords)

    matched_keywords = sorted(keyword for keyword in job_keywords if keyword in resume_keyword_set)
    missing_keywords = sorted(keyword for keyword in job_keywords if keyword not in resume_keyword_set)

    keyword_score = score_keyword_alignment(job_keywords, matched_keywords, normalized_resume)
    section_score = score_sections(detected_sections)
    formatting_score = score_formatting(resume_text, detected_sections, word_count)
    impact_score = score_impact(resume_text)
    readability_score = calculate_readability(word_count, resume_text)

    ats_compatibility = round(
        (keyword_score * 0.4)
        + (section_score * 0.2)
        + (formatting_score * 0.2)
        + (impact_score * 0.2),
        2,
    )
    overall_score = round((ats_compatibility * 0.75) + (readability_score * 0.25), 2)

    breakdown = [
        ScoreBreakdownItem(
            label="Keyword Alignment",
            score=round(keyword_score, 2),
            summary=_keyword_summary(keyword_score, matched_keywords, missing_keywords),
        ),
        ScoreBreakdownItem(
            label="Section Coverage",
            score=round(section_score, 2),
            summary=_section_summary(section_score, detected_sections),
        ),
        ScoreBreakdownItem(
            label="Formatting",
            score=round(formatting_score, 2),
            summary=_formatting_summary(formatting_score),
        ),
        ScoreBreakdownItem(
            label="Impact & Metrics",
            score=round(impact_score, 2),
            summary=_impact_summary(impact_score),
        ),
        ScoreBreakdownItem(
            label="Readability",
            score=round(readability_score, 2),
            summary=_readability_summary(readability_score),
        ),
    ]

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
            category="Formatting & Sections",
            score=round((formatting_score * 0.55) + (section_score * 0.45), 2),
            summary=_formatting_summary(formatting_score),
            details=[
                f"Detected sections: {', '.join(detected_sections) or 'Few standard sections found'}",
                f"Resume length: {word_count} words",
            ],
        ),
        ResumeFeedback(
            category="Impact Signals",
            score=round(impact_score, 2),
            summary=_impact_summary(impact_score),
            details=[
                f"Bullets with metrics: {count_metric_bullets(resume_text)}",
                f"Bullets with action verbs: {count_action_bullets(resume_text)}",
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
        impact_score=impact_score,
        keyword_score=keyword_score,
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
        score_breakdown=breakdown,
    )


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z0-9\+\#\.]{2,}", text)


def extract_keywords(text: str) -> list[str]:
    if not text:
        return []

    keywords: set[str] = set()
    for canonical, aliases in SKILL_ALIASES.items():
        if any(has_phrase(text, alias) for alias in aliases):
            keywords.add(canonical)

    tokens = tokenize(text)
    counts = Counter(token for token in tokens if token not in STOPWORDS and len(token) > 2)
    keywords.update(token for token, count in counts.items() if count >= 2 and token in COMMON_SKILLS)
    keywords.update(extract_relevant_phrases(text))

    return sorted(keywords)[:24]


def extract_relevant_phrases(text: str) -> set[str]:
    tokens = [token for token in tokenize(text) if token not in STOPWORDS]
    phrases: set[str] = set()

    for size in (2, 3):
        for index in range(len(tokens) - size + 1):
            phrase = " ".join(tokens[index : index + size])
            if phrase in COMMON_SKILLS:
                phrases.add(phrase)

    return phrases


def detect_sections(text: str) -> list[str]:
    lowered = text.lower()
    detected = [name.title() for name, pattern in SECTION_PATTERNS.items() if re.search(pattern, lowered)]
    return detected


def score_keyword_alignment(job_keywords: list[str], matched_keywords: list[str], normalized_resume: str) -> float:
    if not job_keywords:
        return 72.0

    coverage = len(matched_keywords) / max(len(job_keywords), 1)
    depth_hits = sum(1 for keyword in matched_keywords if normalized_resume.count(keyword) >= 2)
    depth_ratio = depth_hits / max(len(job_keywords), 1)
    missing_penalty = min(len(job_keywords) - len(matched_keywords), 6) * 3.5

    score = 45 + (coverage * 40) + (depth_ratio * 18) - missing_penalty
    return clamp(score, 25.0, 100.0)


def score_sections(detected_sections: list[str]) -> float:
    essential_sections = {"Contact", "Skills", "Experience", "Education"}
    detected_set = set(detected_sections)
    essential_hits = len(essential_sections.intersection(detected_set))
    bonus_hits = len(detected_set - essential_sections)

    score = 35 + (essential_hits * 12) + (bonus_hits * 6)
    return clamp(score, 30.0, 100.0)


def score_formatting(text: str, detected_sections: list[str], word_count: int) -> float:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    line_count = max(len(lines), 1)
    bullet_lines = sum(1 for line in lines if re.match(r"^[-*•]", line))
    bullet_ratio = bullet_lines / line_count
    uppercase_lines = sum(1 for line in lines if len(line) > 4 and line == line.upper())

    score = 42.0
    if 300 <= word_count <= 850:
        score += 18
    elif 200 <= word_count < 300 or 850 < word_count <= 1000:
        score += 10

    if len(detected_sections) >= 4:
        score += 18
    if 0.18 <= bullet_ratio <= 0.7:
        score += 16
    if uppercase_lines <= max(line_count * 0.08, 2):
        score += 6

    if "table" in text.lower():
        score -= 5

    return clamp(score, 30.0, 100.0)


def score_impact(text: str) -> float:
    bullets = get_substantive_bullets(text)
    if not bullets:
        return 40.0

    metric_bullets = count_metric_bullets(text)
    action_bullets = count_action_bullets(text)
    metric_ratio = metric_bullets / len(bullets)
    action_ratio = action_bullets / len(bullets)

    score = 38 + (metric_ratio * 34) + (action_ratio * 28)
    return clamp(score, 25.0, 100.0)


def count_metric_bullets(text: str) -> int:
    bullets = get_substantive_bullets(text)
    return sum(1 for bullet in bullets if re.search(r"\b\d+[%x\+]?\b|\b(million|thousand|crore|lakh)\b", bullet.lower()))


def count_action_bullets(text: str) -> int:
    bullets = [bullet.lower() for bullet in get_substantive_bullets(text)]
    return sum(1 for bullet in bullets if any(re.search(rf"\b{verb}\b", bullet) for verb in ACTION_VERBS))


def calculate_readability(word_count: int, text: str) -> float:
    sentences = max(estimate_sentence_count(text), 1)
    avg_words = word_count / sentences if sentences else word_count
    penalty = max(avg_words - 24, 0) * 2.0
    score = 90 - penalty
    if word_count < 180:
        score -= 10
    elif word_count > 1000:
        score -= 12
    return clamp(score, 35.0, 100.0)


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


def has_phrase(text: str, phrase: str) -> bool:
    return re.search(rf"(?<![a-z0-9]){re.escape(phrase)}(?![a-z0-9])", text) is not None


def get_substantive_bullets(text: str) -> list[str]:
    bullets = [line.strip() for line in text.splitlines() if re.match(r"^\s*[-*•]", line)]
    return [bullet for bullet in bullets if len(tokenize(normalize_text(bullet))) >= 4]


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(min(value, maximum), minimum)


def build_suggestions(
    *,
    word_count: int,
    detected_sections: list[str],
    missing_keywords: list[str],
    readability_score: float,
    formatting_score: float,
    impact_score: float,
    keyword_score: float,
) -> list[str]:
    suggestions: list[str] = []

    if "Skills" not in detected_sections:
        suggestions.append("Add a dedicated Skills section so ATS systems can identify technical keywords faster.")
    if "Experience" not in detected_sections:
        suggestions.append("Include a clear Experience section with role titles, employers, and measurable achievements.")
    if keyword_score < 70 and missing_keywords:
        suggestions.append(
            f"Align the resume more closely with the job description by adding relevant terms like {', '.join(missing_keywords[:5])}."
        )
    if impact_score < 65:
        suggestions.append("Strengthen bullets with action verbs and numbers that show scope, speed, revenue, or efficiency gains.")
    if word_count > 900:
        suggestions.append("Trim older or less relevant details to keep the resume concise and ATS-friendly.")
    if word_count < 250:
        suggestions.append("Expand project and experience bullets with impact metrics to strengthen relevance.")
    if readability_score < 70:
        suggestions.append("Shorten long sentences and use tighter bullet points to improve readability.")
    if formatting_score < 78:
        suggestions.append("Use standard headings, bullet-based experience entries, and cleaner spacing for better ATS parsing.")

    if not suggestions:
        suggestions.append("The resume is well-structured. Tailor a few role-specific keywords for each application to push the score even higher.")

    return suggestions


def _keyword_summary(score: float, matched_keywords: list[str], missing_keywords: list[str]) -> str:
    if not matched_keywords and missing_keywords:
        return "The resume misses several role-specific keywords from the job description."
    if score >= 80:
        return "The resume aligns strongly with the target role's technical language."
    if score >= 60:
        return "The resume covers many relevant keywords but still has a few important gaps."
    return "Keyword alignment is limited and should be improved for better ATS matching."


def _section_summary(score: float, detected_sections: list[str]) -> str:
    if score >= 85:
        return "The resume includes most of the sections recruiters and ATS tools expect."
    if score >= 65:
        return f"Core structure is present, but sections like Summary, Projects, or Certifications could make it more complete."
    return f"Section coverage is thin. Add clearer headings so screening tools can classify the resume more reliably."


def _formatting_summary(score: float) -> str:
    if score >= 85:
        return "The layout appears ATS-friendly with strong structural signals."
    if score >= 65:
        return "The resume structure is usable, but a few formatting improvements would help."
    return "The resume formatting may confuse ATS parsers and should be standardized."


def _impact_summary(score: float) -> str:
    if score >= 82:
        return "Your bullets show strong evidence of ownership and measurable outcomes."
    if score >= 62:
        return "Some impact is visible, but more metrics would make accomplishments clearer."
    return "The resume needs more achievement-driven bullets with numbers and action verbs."


def _readability_summary(score: float) -> str:
    if score >= 85:
        return "The content reads clearly and is easy to scan quickly."
    if score >= 70:
        return "Readability is solid, though some bullets could be tightened."
    return "The content may be too dense or too brief for fast recruiter review."
