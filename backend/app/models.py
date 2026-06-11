from pydantic import BaseModel, Field


class ResumeFeedback(BaseModel):
    category: str
    score: float
    summary: str
    details: list[str] = Field(default_factory=list)


class ScoreBreakdownItem(BaseModel):
    label: str
    score: float
    summary: str


class ResumeAnalysisResponse(BaseModel):
    overall_score: float
    extraction_confidence: float
    matched_keywords: list[str]
    missing_keywords: list[str]
    detected_sections: list[str]
    word_count: int
    readability_score: float
    ats_compatibility: float
    feedback: list[ResumeFeedback]
    suggestions: list[str]
    preview_text: str
    score_breakdown: list[ScoreBreakdownItem] = Field(default_factory=list)
