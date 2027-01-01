import os
import uuid
import json
import re
import traceback

from pathlib import Path
from datetime import datetime, timezone

from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.responses import StreamingResponse
from openai import OpenAI
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.resume_parser import extract_resume_text
from backend.resume_analyzer import analyze_resume
from backend.question_generator import generate_interview_questions
from backend.evaluator import evaluate_answer
from backend.pdf_report import generate_interview_pdf

from backend.interview_engine import (
    start_interview,
    submit_answer,
    get_interview_session,
    serialize_interview_session,
    restore_session_if_needed
)

from database.database import (
    SessionLocal,
    Candidate,
    Interview,
    InterviewQuestion,
    InterviewAnswer,
    InterviewSession,
    ResumeProfile,
    create_tables
)


# ==========================================
# 1. ENVIRONMENT CONFIGURATION
# ==========================================

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise RuntimeError(
        "GROQ_API_KEY not found. Configure it in your .env file."
    )


# ==========================================
# 2. GROQ CONFIGURATION
# ==========================================

client = OpenAI(
    api_key=GROQ_API_KEY,
    base_url="https://api.groq.com/openai/v1"
)

MODEL_NAME = "openai/gpt-oss-20b"

TRANSCRIPTION_MODEL = "whisper-large-v3-turbo"


# ==========================================
# 3. FASTAPI CONFIGURATION
# ==========================================

app = FastAPI(
    title="AI Interviewer API",
    description="AI-powered Resume Analysis and Interview Platform",
    version="3.6.0"
)


# ==========================================
# 4. DIRECTORY CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

UPLOAD_DIR = BASE_DIR / "uploads"

UPLOAD_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ==========================================
# 5. SECURITY CONFIGURATION
# ==========================================

MAX_RESUME_SIZE = 10 * 1024 * 1024

MAX_AUDIO_SIZE = 25 * 1024 * 1024

MAX_ANSWER_LENGTH = 10000

MAX_NAME_LENGTH = 100

MAX_JOB_ROLE_LENGTH = 150

MAX_EVALUATION_POINTS = 30

MAX_QUESTION_LENGTH = 5000

MAX_EXPERIENCE_LENGTH = 50


# ==========================================
# 6. DATABASE SESSION MAPPING
# ==========================================

session_database_map = {}


# ==========================================
# 7. DATABASE DEPENDENCY
# ==========================================

def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


# ==========================================
# 8. PYDANTIC REQUEST MODELS
# ==========================================

class ResumeAnalysisRequest(BaseModel):

    filename: str = Field(
        ...,
        min_length=1,
        max_length=100
    )


class ResumeProfileUpdateRequest(BaseModel):

    profile: dict


class InterviewQuestionRequest(BaseModel):

    filename: str = Field(
        ...,
        min_length=1,
        max_length=100
    )

    job_role: str = Field(
        ...,
        min_length=2,
        max_length=MAX_JOB_ROLE_LENGTH
    )

    experience_level: str = Field(
        ...,
        min_length=2,
        max_length=MAX_EXPERIENCE_LENGTH
    )

    number_of_questions: int = Field(
        default=8,
        ge=1,
        le=20
    )


class AnswerEvaluationRequest(BaseModel):

    question: str = Field(
        ...,
        min_length=1,
        max_length=MAX_QUESTION_LENGTH
    )

    candidate_answer: str = Field(
        ...,
        min_length=1,
        max_length=MAX_ANSWER_LENGTH
    )

    job_role: str = Field(
        ...,
        min_length=2,
        max_length=MAX_JOB_ROLE_LENGTH
    )

    evaluation_points: list = Field(
        default_factory=list
    )


class StartInterviewRequest(BaseModel):

    filename: str = Field(
        ...,
        min_length=1,
        max_length=100
    )

    candidate_name: str = Field(
        default="Candidate",
        min_length=1,
        max_length=MAX_NAME_LENGTH
    )

    job_role: str = Field(
        ...,
        min_length=2,
        max_length=MAX_JOB_ROLE_LENGTH
    )

    experience_level: str = Field(
        ...,
        min_length=2,
        max_length=MAX_EXPERIENCE_LENGTH
    )

    number_of_questions: int = Field(
        default=8,
        ge=1,
        le=20
    )


class SubmitAnswerRequest(BaseModel):

    session_id: str = Field(
        ...,
        min_length=1,
        max_length=100
    )

    candidate_answer: str = Field(
        ...,
        min_length=1,
        max_length=MAX_ANSWER_LENGTH
    )


# ==========================================
# 9. GENERAL HELPER FUNCTIONS
# ==========================================

def get_resume_path(filename):

    """
    Validates resume filenames and prevents
    directory traversal attacks.
    """

    if not filename or not isinstance(filename, str):

        raise HTTPException(
            status_code=400,
            detail="Invalid resume filename."
        )

    # Only accept filenames generated by uuid.uuid4().hex.

    if not re.fullmatch(
        r"[a-f0-9]{32}\.pdf",
        filename
    ):

        raise HTTPException(
            status_code=400,
            detail="Invalid resume filename."
        )

    file_path = (UPLOAD_DIR / filename).resolve()

    if file_path.parent != UPLOAD_DIR.resolve():

        raise HTTPException(
            status_code=400,
            detail="Invalid file path."
        )

    return file_path


def validate_text(value, field_name, maximum_length):

    if not isinstance(value, str) or not value.strip():

        raise HTTPException(
            status_code=400,
            detail=f"{field_name} cannot be empty."
        )

    if len(value.strip()) > maximum_length:

        raise HTTPException(
            status_code=400,
            detail=f"{field_name} exceeds the allowed length."
        )

    return value.strip()


def parse_json_field(value, default=None):

    if default is None:
        default = []

    if not value:
        return default

    if isinstance(value, (dict, list)):
        return value

    try:
        return json.loads(value)

    except (json.JSONDecodeError, TypeError):
        return default


def log_internal_error():

    """
    Logs the actual exception on the server
    without exposing internal details to users.
    """

    traceback.print_exc()


# ==========================================
# 10. RESUME PROFILE HELPERS
# ==========================================

def get_or_create_resume_profile(
    db,
    filename,
    resume_text=None
):

    existing_profile = db.query(
        ResumeProfile
    ).filter(
        ResumeProfile.filename == filename
    ).first()

    if existing_profile:

        edited_profile = parse_json_field(
            existing_profile.edited_profile,
            {}
        )

        if not isinstance(edited_profile, dict):

            raise RuntimeError(
                "Saved resume profile has an invalid format."
            )

        return existing_profile, edited_profile

    if resume_text is None:

        file_path = get_resume_path(filename)

        if not file_path.exists():

            raise HTTPException(
                status_code=404,
                detail="Resume file not found."
            )

        resume_text = extract_resume_text(
            str(file_path)
        )

    if not resume_text or not resume_text.strip():

        raise HTTPException(
            status_code=400,
            detail="Could not extract text from resume."
        )

    analysis = analyze_resume(resume_text)

    if not isinstance(analysis, dict):

        raise RuntimeError(
            "Resume analyzer returned an invalid profile."
        )

    analysis_json = json.dumps(
        analysis,
        ensure_ascii=False
    )

    profile_record = ResumeProfile(
        filename=filename,
        original_analysis=analysis_json,
        edited_profile=analysis_json
    )

    db.add(profile_record)

    db.flush()

    return profile_record, analysis


def update_resume_profile_record(
    db,
    filename,
    edited_profile
):

    if not isinstance(edited_profile, dict):

        raise HTTPException(
            status_code=400,
            detail="Resume profile must be a JSON object."
        )

    if not edited_profile:

        raise HTTPException(
            status_code=400,
            detail="Resume profile cannot be empty."
        )

    profile_record, _ = get_or_create_resume_profile(
        db,
        filename
    )

    profile_record.edited_profile = json.dumps(
        edited_profile,
        ensure_ascii=False
    )

    profile_record.updated_at = datetime.now(
        timezone.utc
    )

    db.flush()

    return profile_record


# ==========================================
# 11. PERSISTENT SESSION HELPERS
# ==========================================

def save_persistent_session(
    db,
    session_id,
    interview_id
):

    engine_session = get_interview_session(
        session_id
    )

    if not engine_session:

        raise RuntimeError(
            "Cannot save session: engine session not found."
        )

    session_data = serialize_interview_session(
        session_id
    )

    if not session_data:

        raise RuntimeError(
            "Could not serialize interview session."
        )

    session_json = json.dumps(
        session_data,
        ensure_ascii=False
    )

    persistent_record = db.query(
        InterviewSession
    ).filter(
        InterviewSession.session_id == session_id
    ).first()

    if persistent_record:

        persistent_record.interview_id = interview_id

        persistent_record.session_data = session_json

        persistent_record.updated_at = datetime.now(
            timezone.utc
        )

    else:

        persistent_record = InterviewSession(
            session_id=session_id,
            interview_id=interview_id,
            session_data=session_json,
            updated_at=datetime.now(timezone.utc)
        )

        db.add(persistent_record)

    db.flush()

    session_database_map[session_id] = interview_id

    return persistent_record


def load_persistent_session(
    db,
    session_id
):

    persistent_record = db.query(
        InterviewSession
    ).filter(
        InterviewSession.session_id == session_id
    ).first()

    if not persistent_record:
        return None

    interview = db.query(Interview).filter(
        Interview.id == persistent_record.interview_id
    ).first()

    if not interview or interview.status != "in_progress":
        return None

    restored_session = restore_session_if_needed(
        session_id,
        persistent_record.session_data
    )

    if not restored_session:
        return None

    session_database_map[session_id] = interview.id

    return restored_session


def get_persistent_session_by_interview(
    db,
    interview_id
):

    return db.query(
        InterviewSession
    ).filter(
        InterviewSession.interview_id == interview_id
    ).first()


def get_or_restore_session(
    db,
    session_id
):

    engine_session = get_interview_session(
        session_id
    )

    if engine_session:
        return engine_session

    return load_persistent_session(
        db,
        session_id
    )


# ==========================================
# 12. DATABASE QUESTION HELPERS
# ==========================================

def get_main_question_db_record(
    db,
    interview_id,
    main_question_number
):

    return db.query(
        InterviewQuestion
    ).filter(
        InterviewQuestion.interview_id == interview_id,
        InterviewQuestion.question_number == main_question_number,
        InterviewQuestion.is_follow_up == False
    ).first()


def get_or_create_follow_up_db_record(
    db,
    interview_id,
    parent_question,
    follow_up_data
):

    follow_up_number = follow_up_data.get(
        "follow_up_number"
    )

    existing = db.query(
        InterviewQuestion
    ).filter(
        InterviewQuestion.interview_id == interview_id,
        InterviewQuestion.parent_question_id == parent_question.id,
        InterviewQuestion.follow_up_number == follow_up_number
    ).first()

    if existing:

        existing.question_text = follow_up_data.get(
            "question",
            existing.question_text
        )

        return existing

    last_question = db.query(
        InterviewQuestion
    ).filter(
        InterviewQuestion.interview_id == interview_id
    ).order_by(
        InterviewQuestion.question_number.desc()
    ).first()

    next_question_number = (
        last_question.question_number + 1
        if last_question
        else 1
    )

    new_question = InterviewQuestion(
        interview_id=interview_id,
        question_number=next_question_number,
        question_text=follow_up_data.get("question", ""),
        is_follow_up=True,
        parent_question_id=parent_question.id,
        follow_up_number=follow_up_number
    )

    db.add(new_question)

    db.flush()

    return new_question


def update_main_question_db_record(
    db,
    interview_id,
    main_question_data
):

    main_question_number = main_question_data.get(
        "question_number"
    )

    question_record = get_main_question_db_record(
        db,
        interview_id,
        main_question_number
    )

    if not question_record:

        raise RuntimeError(
            f"Main question {main_question_number} was not found."
        )

    question_record.question_text = main_question_data.get(
        "question",
        question_record.question_text
    )

    return question_record


# ==========================================
# 13. SAVE ANSWER TO DATABASE
# ==========================================

def save_answer_to_database(
    db,
    question_record,
    candidate_answer,
    evaluation
):

    answer_record = db.query(
        InterviewAnswer
    ).filter(
        InterviewAnswer.question_id == question_record.id
    ).first()

    evaluation_json = json.dumps(
        evaluation,
        ensure_ascii=False
    )

    strengths_json = json.dumps(
        evaluation.get("strengths", []),
        ensure_ascii=False
    )

    improvements_json = json.dumps(
        evaluation.get("weaknesses", []),
        ensure_ascii=False
    )

    if answer_record:

        answer_record.candidate_answer = candidate_answer

        answer_record.score = evaluation.get(
            "overall_score", 0
        )

        answer_record.evaluation = evaluation_json

        answer_record.strengths = strengths_json

        answer_record.improvements = improvements_json

    else:

        answer_record = InterviewAnswer(
            question_id=question_record.id,
            candidate_answer=candidate_answer,
            score=evaluation.get("overall_score", 0),
            evaluation=evaluation_json,
            strengths=strengths_json,
            improvements=improvements_json
        )

        db.add(answer_record)

    db.flush()

    return answer_record


# ==========================================
# 14. PREPARE QUESTION HISTORY
# ==========================================

def prepare_question_history(question_record):

    answer = question_record.answer

    evaluation = {}

    strengths = []

    improvements = []

    candidate_answer = None

    score = None

    difficulty = "Unknown"

    if answer:

        evaluation = parse_json_field(
            answer.evaluation,
            {}
        )

        strengths = parse_json_field(
            answer.strengths,
            []
        )

        improvements = parse_json_field(
            answer.improvements,
            []
        )

        candidate_answer = answer.candidate_answer

        score = answer.score

        difficulty = evaluation.get(
            "_difficulty",
            "Unknown"
        )

    if question_record.is_follow_up:

        parent = question_record.parent_question

        main_question_number = (
            parent.question_number
            if parent
            else None
        )

    else:

        main_question_number = question_record.question_number

    return {
        "id": question_record.id,
        "question_number": question_record.question_number,
        "question": question_record.question_text,
        "is_follow_up": question_record.is_follow_up,
        "follow_up_number": question_record.follow_up_number,
        "parent_question_id": question_record.parent_question_id,
        "main_question_number": main_question_number,
        "difficulty": difficulty,
        "candidate_answer": candidate_answer,
        "score": score,
        "evaluation": evaluation,
        "strengths": strengths,
        "improvements": improvements
    }


# ==========================================
# 15. APPLICATION STARTUP
# ==========================================

@app.on_event("startup")
def startup_event():

    create_tables()

    print("AI Interviewer API started successfully.")

    print("Database tables checked and initialized.")

    print("Resume profile editing is enabled.")

    print("Persistent interview recovery is enabled.")

    print("Professional PDF interview reports are enabled.")

    print("Security validation is enabled.")


# ==========================================
# 16. HOME ENDPOINT
# ==========================================

@app.get("/")
def home():

    return {
        "message": "Welcome to AI Interviewer API",
        "version": "3.6.0",
        "status": "running"
    }


# ==========================================
# 17. TEST GROQ CONNECTION
# ==========================================

@app.get("/test-groq")
def test_groq():

    try:

        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {
                    "role": "user",
                    "content": "Reply with: Groq connection successful."
                }
            ],
            temperature=0
        )

        return {
            "status": "success",
            "message": response.choices[0].message.content
        }

    except Exception:

        log_internal_error()

        raise HTTPException(
            status_code=502,
            detail="Groq service is temporarily unavailable."
        )


# ==========================================
# 18. SECURE RESUME UPLOAD
# ==========================================

@app.post("/upload-resume")
async def upload_resume(
    file: UploadFile = File(...)
):

    if not file.filename or not file.filename.lower().endswith(".pdf"):

        raise HTTPException(
            status_code=400,
            detail="Only PDF resumes are supported."
        )

    unique_filename = f"{uuid.uuid4().hex}.pdf"

    file_path = get_resume_path(unique_filename)

    try:

        # Read only the permitted size plus one byte.

        content = await file.read(
            MAX_RESUME_SIZE + 1
        )

        if not content:

            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty."
            )

        if len(content) > MAX_RESUME_SIZE:

            raise HTTPException(
                status_code=413,
                detail="Resume exceeds the 10 MB upload limit."
            )

        # Check actual PDF signature.

        if not content.startswith(b"%PDF-"):

            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file."
            )

        with open(file_path, "wb") as buffer:

            buffer.write(content)

        extracted_text = extract_resume_text(
            str(file_path)
        )

        return {
            "message": "Resume uploaded successfully.",
            "filename": unique_filename,
            "characters_extracted": len(extracted_text),
            "extracted_text": extracted_text
        }

    except HTTPException:

        if file_path.exists():
            file_path.unlink()

        raise

    except Exception:

        if file_path.exists():
            file_path.unlink()

        log_internal_error()

        raise HTTPException(
            status_code=400,
            detail="Resume processing failed. Please upload a valid PDF."
        )

    finally:

        await file.close()


# ==========================================
# 19. ANALYZE RESUME
# ==========================================

@app.post("/analyze-resume")
def analyze_resume_endpoint(
    request: ResumeAnalysisRequest,
    db: Session = Depends(get_db)
):

    try:

        file_path = get_resume_path(
            request.filename
        )

        if not file_path.exists():

            raise HTTPException(
                status_code=404,
                detail="Resume file not found."
            )

        resume_text = extract_resume_text(
            str(file_path)
        )

        if not resume_text.strip():

            raise HTTPException(
                status_code=400,
                detail="Could not extract text from resume."
            )

        profile_record, profile = get_or_create_resume_profile(
            db=db,
            filename=request.filename,
            resume_text=resume_text
        )

        db.commit()

        return {
            "message": "Resume analyzed successfully.",
            "filename": request.filename,
            "analysis": profile,
            "original_analysis": parse_json_field(
                profile_record.original_analysis,
                {}
            )
        }

    except HTTPException:

        db.rollback()

        raise

    except ValueError:

        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Unable to process this resume PDF."
        )

    except Exception:

        db.rollback()

        log_internal_error()

        raise HTTPException(
            status_code=500,
            detail="Resume analysis failed. Please try again."
        )


# ==========================================
# 20. GET SAVED RESUME PROFILE
# ==========================================

@app.get("/resume-profile/{filename}")
def get_resume_profile_endpoint(
    filename: str,
    db: Session = Depends(get_db)
):

    try:

        file_path = get_resume_path(filename)

        if not file_path.exists():

            raise HTTPException(
                status_code=404,
                detail="Resume file not found."
            )

        profile_record, profile = get_or_create_resume_profile(
            db=db,
            filename=filename
        )

        db.commit()

        original_analysis = parse_json_field(
            profile_record.original_analysis,
            {}
        )

        return {
            "message": "Resume profile retrieved successfully.",
            "filename": filename,
            "profile": profile,
            "original_analysis": original_analysis,
            "created_at": (
                profile_record.created_at.isoformat()
                if profile_record.created_at
                else None
            ),
            "updated_at": (
                profile_record.updated_at.isoformat()
                if profile_record.updated_at
                else None
            )
        }

    except HTTPException:

        db.rollback()

        raise

    except Exception:

        db.rollback()

        log_internal_error()

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve resume profile."
        )


# ==========================================
# 21. UPDATE RESUME PROFILE
# ==========================================

@app.put("/resume-profile/{filename}")
def update_resume_profile_endpoint(
    filename: str,
    request: ResumeProfileUpdateRequest,
    db: Session = Depends(get_db)
):

    try:

        file_path = get_resume_path(filename)

        if not file_path.exists():

            raise HTTPException(
                status_code=404,
                detail="Resume file not found."
            )

        profile_record = update_resume_profile_record(
            db=db,
            filename=filename,
            edited_profile=request.profile
        )

        db.commit()

        return {
            "message": "Resume profile updated successfully.",
            "filename": filename,
            "profile": parse_json_field(
                profile_record.edited_profile,
                {}
            ),
            "updated_at": (
                profile_record.updated_at.isoformat()
                if profile_record.updated_at
                else None
            )
        }

    except HTTPException:

        db.rollback()

        raise

    except Exception:

        db.rollback()

        log_internal_error()

        raise HTTPException(
            status_code=500,
            detail="Could not update resume profile."
        )


# ==========================================
# 22. GENERATE INTERVIEW QUESTIONS
# ==========================================

@app.post("/generate-questions")
def generate_questions_endpoint(
    request: InterviewQuestionRequest,
    db: Session = Depends(get_db)
):

    try:

        file_path = get_resume_path(
            request.filename
        )

        if not file_path.exists():

            raise HTTPException(
                status_code=404,
                detail="Resume file not found."
            )

        validate_text(
            request.job_role,
            "Job role",
            MAX_JOB_ROLE_LENGTH
        )

        validate_text(
            request.experience_level,
            "Experience level",
            MAX_EXPERIENCE_LENGTH
        )

        resume_text = extract_resume_text(
            str(file_path)
        )

        _, resume_analysis = get_or_create_resume_profile(
            db=db,
            filename=request.filename,
            resume_text=resume_text
        )

        db.commit()

        result = generate_interview_questions(
            resume_analysis=resume_analysis,
            job_role=request.job_role,
            experience_level=request.experience_level,
            number_of_questions=request.number_of_questions
        )

        return result

    except HTTPException:

        db.rollback()

        raise

    except Exception:

        db.rollback()

        log_internal_error()

        raise HTTPException(
            status_code=500,
            detail="Question generation failed. Please try again."
        )


# ==========================================
# 23. EVALUATE ANSWER
# ==========================================

@app.post("/evaluate-answer")
def evaluate_answer_endpoint(
    request: AnswerEvaluationRequest
):

    try:

        validate_text(
            request.question,
            "Question",
            MAX_QUESTION_LENGTH
        )

        validate_text(
            request.candidate_answer,
            "Candidate answer",
            MAX_ANSWER_LENGTH
        )

        validate_text(
            request.job_role,
            "Job role",
            MAX_JOB_ROLE_LENGTH
        )

        if len(request.evaluation_points) > MAX_EVALUATION_POINTS:

            raise HTTPException(
                status_code=400,
                detail="Too many evaluation points."
            )

        evaluation = evaluate_answer(
            question=request.question,
            candidate_answer=request.candidate_answer,
            job_role=request.job_role,
            evaluation_points=request.evaluation_points
        )

        return {
            "message": "Answer evaluated successfully.",
            "evaluation": evaluation
        }

    except HTTPException:
        raise

    except Exception:

        log_internal_error()

        raise HTTPException(
            status_code=500,
            detail="Answer evaluation failed. Please try again."
        )


# ==========================================
# 24. START INTERVIEW
# ==========================================

@app.post("/start-interview")
def start_interview_endpoint(
    request: StartInterviewRequest,
    db: Session = Depends(get_db)
):

    try:

        file_path = get_resume_path(
            request.filename
        )

        if not file_path.exists():

            raise HTTPException(
                status_code=404,
                detail="Resume file not found."
            )

        candidate_name = validate_text(
            request.candidate_name,
            "Candidate name",
            MAX_NAME_LENGTH
        )

        job_role = validate_text(
            request.job_role,
            "Job role",
            MAX_JOB_ROLE_LENGTH
        )

        experience_level = validate_text(
            request.experience_level,
            "Experience level",
            MAX_EXPERIENCE_LENGTH
        )

        resume_text = extract_resume_text(
            str(file_path)
        )

        _, resume_analysis = get_or_create_resume_profile(
            db=db,
            filename=request.filename,
            resume_text=resume_text
        )

        db.commit()

        result = start_interview(
            resume_analysis=resume_analysis,
            job_role=job_role,
            experience_level=experience_level,
            number_of_questions=request.number_of_questions
        )

        session_id = result["session_id"]

        engine_session = get_interview_session(
            session_id
        )

        if not engine_session:

            raise RuntimeError(
                "Could not retrieve interview session."
            )

        candidate = Candidate(
            name=candidate_name
        )

        db.add(candidate)

        db.flush()

        interview = Interview(
            candidate_id=candidate.id,
            job_role=job_role,
            experience_level=experience_level,
            status="in_progress"
        )

        db.add(interview)

        db.flush()

        for question in engine_session["questions"]:

            question_record = InterviewQuestion(
                interview_id=interview.id,
                question_number=question["question_number"],
                question_text=question["question"],
                is_follow_up=False,
                parent_question_id=None,
                follow_up_number=None
            )

            db.add(question_record)

        db.flush()

        save_persistent_session(
            db,
            session_id,
            interview.id
        )

        db.commit()

        result["database_interview_id"] = interview.id

        result["candidate_name"] = candidate_name

        return result

    except HTTPException:

        db.rollback()

        raise

    except Exception:

        db.rollback()

        log_internal_error()

        raise HTTPException(
            status_code=500,
            detail="Could not start the interview. Please try again."
        )


# ==========================================
# 25. SUBMIT INTERVIEW ANSWER
# ==========================================

@app.post("/submit-answer")
def submit_interview_answer(
    request: SubmitAnswerRequest,
    db: Session = Depends(get_db)
):

    try:

        candidate_answer = validate_text(
            request.candidate_answer,
            "Candidate answer",
            MAX_ANSWER_LENGTH
        )

        session_id = request.session_id

        engine_session = get_or_restore_session(
            db,
            session_id
        )

        if not engine_session:

            raise HTTPException(
                status_code=404,
                detail="Interview session not found or expired."
            )

        interview_id = session_database_map.get(
            session_id
        )

        if not interview_id:

            raise HTTPException(
                status_code=404,
                detail="Interview database record not found."
            )

        if engine_session.get("status") != "in_progress":

            raise HTTPException(
                status_code=400,
                detail="This interview is already completed."
            )

        active_question = dict(
            engine_session["current_question_data"]
        )

        main_question_number = active_question.get(
            "main_question_number",
            engine_session["current_question_index"] + 1
        )

        parent_question = get_main_question_db_record(
            db,
            interview_id,
            main_question_number
        )

        if not parent_question:

            raise RuntimeError(
                "Original main question not found in database."
            )

        if active_question.get("is_follow_up"):

            question_record = get_or_create_follow_up_db_record(
                db=db,
                interview_id=interview_id,
                parent_question=parent_question,
                follow_up_data=active_question
            )

        else:

            question_record = parent_question

            question_record.question_text = active_question.get(
                "question",
                question_record.question_text
            )

        result = submit_answer(
            session_id=session_id,
            candidate_answer=candidate_answer
        )

        evaluation = dict(
            result.get("evaluation", {})
        )

        evaluation["_difficulty"] = active_question.get(
            "difficulty",
            "Unknown"
        )

        save_answer_to_database(
            db=db,
            question_record=question_record,
            candidate_answer=candidate_answer,
            evaluation=evaluation
        )

        updated_session = get_interview_session(
            session_id
        )

        if (
            updated_session
            and updated_session.get("status") == "in_progress"
        ):

            next_active_question = updated_session.get(
                "current_question_data"
            )

            if next_active_question:

                next_main_number = next_active_question.get(
                    "main_question_number",
                    updated_session["current_question_index"] + 1
                )

                next_parent = get_main_question_db_record(
                    db,
                    interview_id,
                    next_main_number
                )

                if not next_parent:

                    raise RuntimeError(
                        "Next main question was not found in database."
                    )

                if next_active_question.get("is_follow_up"):

                    get_or_create_follow_up_db_record(
                        db=db,
                        interview_id=interview_id,
                        parent_question=next_parent,
                        follow_up_data=next_active_question
                    )

                else:

                    next_parent.question_text = (
                        next_active_question.get(
                            "question",
                            next_parent.question_text
                        )
                    )

        interview = db.query(
            Interview
        ).filter(
            Interview.id == interview_id
        ).first()

        if not interview:

            raise RuntimeError(
                "Interview database record not found."
            )

        if result.get("status") == "completed":

            final_report = result.get(
                "final_report",
                {}
            )

            interview.status = "completed"

            interview.overall_score = final_report.get(
                "overall_score",
                0
            )

            interview.final_report = json.dumps(
                final_report,
                ensure_ascii=False
            )

            persistent_record = get_persistent_session_by_interview(
                db,
                interview_id
            )

            if persistent_record:
                db.delete(persistent_record)

        else:

            save_persistent_session(
                db,
                session_id,
                interview_id
            )

        db.commit()

        if result.get("status") == "completed":

            session_database_map.pop(
                session_id,
                None
            )

        return result

    except HTTPException:

        db.rollback()

        raise

    except Exception:

        db.rollback()

        log_internal_error()

        raise HTTPException(
            status_code=500,
            detail="Could not submit your answer. Please try again."
        )


# ==========================================
# 26. RESUME INTERVIEW
# ==========================================

@app.get("/resume-interview/{interview_id}")
def resume_interview(
    interview_id: int,
    db: Session = Depends(get_db)
):

    try:

        interview = db.query(
            Interview
        ).filter(
            Interview.id == interview_id
        ).first()

        if not interview:

            raise HTTPException(
                status_code=404,
                detail="Interview not found."
            )

        if interview.status != "in_progress":

            raise HTTPException(
                status_code=400,
                detail="This interview is not in progress."
            )

        persistent_record = get_persistent_session_by_interview(
            db,
            interview_id
        )

        if not persistent_record:

            raise HTTPException(
                status_code=404,
                detail="Saved interview session not found."
            )

        session_id = persistent_record.session_id

        engine_session = get_or_restore_session(
            db,
            session_id
        )

        if not engine_session:

            raise HTTPException(
                status_code=500,
                detail="Could not restore interview session."
            )

        candidate = db.query(
            Candidate
        ).filter(
            Candidate.id == interview.candidate_id
        ).first()

        active_question = engine_session.get(
            "current_question_data",
            {}
        )

        return {
            "message": "Interview session restored successfully.",
            "status": "in_progress",
            "session_id": session_id,
            "database_interview_id": interview.id,
            "candidate_name": (
                candidate.name
                if candidate
                else "Unknown"
            ),
            "job_role": interview.job_role,
            "experience_level": interview.experience_level,
            "question": active_question.get(
                "question",
                ""
            ),
            "question_number": (
                engine_session.get("current_question_index", 0) + 1
            ),
            "total_questions": len(
                engine_session.get("questions", [])
            ),
            "is_follow_up": active_question.get(
                "is_follow_up",
                False
            ),
            "follow_up_number": active_question.get(
                "follow_up_number"
            ),
            "follow_up_count": engine_session.get(
                "follow_up_count_for_current",
                0
            ),
            "difficulty": active_question.get(
                "difficulty",
                "Medium"
            )
        }

    except HTTPException:
        raise

    except Exception:

        log_internal_error()

        raise HTTPException(
            status_code=500,
            detail="Interview recovery failed. Please try again."
        )


# ==========================================
# 27. INTERVIEW HISTORY
# ==========================================

@app.get("/interview-history")
def get_interview_history(
    db: Session = Depends(get_db)
):

    try:

        interviews = db.query(
            Interview
        ).order_by(
            Interview.created_at.desc()
        ).all()

        history = []

        for interview in interviews:

            candidate = db.query(
                Candidate
            ).filter(
                Candidate.id == interview.candidate_id
            ).first()

            history.append({
                "interview_id": interview.id,
                "candidate_name": (
                    candidate.name
                    if candidate
                    else "Unknown"
                ),
                "job_role": interview.job_role,
                "experience_level": interview.experience_level,
                "status": interview.status,
                "overall_score": interview.overall_score,
                "created_at": (
                    interview.created_at.isoformat()
                    if interview.created_at
                    else None
                )
            })

        return {
            "total_interviews": len(history),
            "interviews": history
        }

    except Exception:

        log_internal_error()

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve interview history."
        )


# ==========================================
# 28. INTERVIEW HISTORY DETAILS
# ==========================================

@app.get("/interview-history/{interview_id}")
def get_interview_history_details(
    interview_id: int,
    db: Session = Depends(get_db)
):

    try:

        interview = db.query(
            Interview
        ).filter(
            Interview.id == interview_id
        ).first()

        if not interview:

            raise HTTPException(
                status_code=404,
                detail="Interview not found."
            )

        candidate = db.query(
            Candidate
        ).filter(
            Candidate.id == interview.candidate_id
        ).first()

        question_records = db.query(
            InterviewQuestion
        ).filter(
            InterviewQuestion.interview_id == interview_id
        ).all()

        question_records.sort(
            key=lambda question: (
                (
                    question.parent_question.question_number
                    if question.is_follow_up
                    and question.parent_question
                    else question.question_number
                ),
                1 if question.is_follow_up else 0,
                question.follow_up_number or 0
            )
        )

        questions = []

        for question_record in question_records:

            questions.append(
                prepare_question_history(question_record)
            )

        final_report = parse_json_field(
            interview.final_report,
            {}
        )

        return {
            "interview_id": interview.id,
            "candidate": {
                "id": candidate.id if candidate else None,
                "name": candidate.name if candidate else "Unknown"
            },
            "job_role": interview.job_role,
            "experience_level": interview.experience_level,
            "status": interview.status,
            "overall_score": interview.overall_score,
            "created_at": (
                interview.created_at.isoformat()
                if interview.created_at
                else None
            ),
            "final_report": final_report,
            "questions": questions
        }

    except HTTPException:
        raise

    except Exception:

        log_internal_error()

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve interview details."
        )


# ==========================================
# 29. DOWNLOAD PROFESSIONAL PDF REPORT
# ==========================================

@app.get("/interview-report/{interview_id}/pdf")
def download_interview_report_pdf(
    interview_id: int,
    db: Session = Depends(get_db)
):

    try:

        interview = db.query(
            Interview
        ).filter(
            Interview.id == interview_id
        ).first()

        if not interview:

            raise HTTPException(
                status_code=404,
                detail="Interview not found."
            )

        if interview.status != "completed":

            raise HTTPException(
                status_code=400,
                detail="PDF report is available only for completed interviews."
            )

        candidate = db.query(
            Candidate
        ).filter(
            Candidate.id == interview.candidate_id
        ).first()

        question_records = db.query(
            InterviewQuestion
        ).filter(
            InterviewQuestion.interview_id == interview_id
        ).all()

        question_records.sort(
            key=lambda question: (
                (
                    question.parent_question.question_number
                    if question.is_follow_up
                    and question.parent_question
                    else question.question_number
                ),
                1 if question.is_follow_up else 0,
                question.follow_up_number or 0
            )
        )

        final_report = parse_json_field(
            interview.final_report,
            {}
        )

        if not final_report:

            raise HTTPException(
                status_code=404,
                detail="Final interview report not found."
            )

        pdf_buffer = generate_interview_pdf(
            interview=interview,
            candidate=candidate,
            questions=question_records,
            final_report=final_report
        )

        return StreamingResponse(
            pdf_buffer,
            media_type="application/pdf",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="interview_report_{interview_id}.pdf"'
                )
            }
        )

    except HTTPException:
        raise

    except Exception:

        log_internal_error()

        raise HTTPException(
            status_code=500,
            detail="PDF report generation failed. Please try again."
        )


# ==========================================
# 30. AUDIO TRANSCRIPTION
# ==========================================

@app.post("/transcribe-audio")
async def transcribe_audio(
    file: UploadFile = File(...)
):

    allowed_extensions = {
        ".wav",
        ".mp3",
        ".m4a",
        ".webm",
        ".ogg",
        ".mp4",
        ".mpeg",
        ".mpga"
    }

    if not file.filename:

        raise HTTPException(
            status_code=400,
            detail="Audio filename is missing."
        )

    extension = Path(file.filename).suffix.lower()

    if extension not in allowed_extensions:

        raise HTTPException(
            status_code=400,
            detail="Unsupported audio file format."
        )

    try:

        # Read maximum permitted size plus one byte.

        audio_bytes = await file.read(
            MAX_AUDIO_SIZE + 1
        )

        if not audio_bytes:

            raise HTTPException(
                status_code=400,
                detail="Uploaded audio file is empty."
            )

        if len(audio_bytes) > MAX_AUDIO_SIZE:

            raise HTTPException(
                status_code=413,
                detail="Audio file exceeds the 25 MB limit."
            )

        transcription = client.audio.transcriptions.create(
            model=TRANSCRIPTION_MODEL,
            file=(
                file.filename,
                audio_bytes,
                file.content_type or "application/octet-stream"
            )
        )

        return {
            "status": "success",
            "transcription": transcription.text
        }

    except HTTPException:
        raise

    except Exception:

        log_internal_error()

        raise HTTPException(
            status_code=502,
            detail="Audio transcription failed. Please try again."
        )

    finally:

        await file.close()