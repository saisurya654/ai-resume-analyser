from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from .parser import extract_resume_text
from .scoring import analyze_resume


router = APIRouter(prefix="/api", tags=["resume-analysis"])


@router.post("/analyze")
async def analyze_resume_endpoint(
    resume: UploadFile = File(...),
    job_description: str = Form(default=""),
):
    try:
        content = await resume.read()
        text, extraction_confidence = extract_resume_text(resume.filename or "resume.txt", content)
        if not text.strip():
            raise ValueError("No readable text was found in the uploaded resume.")

        analysis = analyze_resume(text, job_description)
        payload = analysis.model_dump()
        payload["extraction_confidence"] = extraction_confidence
        return payload
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:  # pragma: no cover
        raise HTTPException(status_code=500, detail="Resume analysis failed.") from error

