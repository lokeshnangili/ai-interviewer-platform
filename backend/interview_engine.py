import uuid
import json
import copy

from backend.question_generator import (
    generate_interview_questions,
    generate_follow_up_question,
    generate_adaptive_question
)

from backend.evaluator import evaluate_answer


# ==========================================
# 1. INTERVIEW SESSION STORAGE
# ==========================================

interview_sessions = {}

MAX_FOLLOW_UPS = 2

DIFFICULTY_LEVELS = ["Easy", "Medium", "Hard"]


# ==========================================
# 2. ADAPTIVE DIFFICULTY CONFIGURATION
# ==========================================

STRONG_SCORE = 8.0
WEAK_SCORE = 5.0


def adjust_difficulty(current_difficulty, score):

    if current_difficulty not in DIFFICULTY_LEVELS:
        current_difficulty = "Medium"

    current_index = DIFFICULTY_LEVELS.index(
        current_difficulty
    )

    if score >= STRONG_SCORE:
        next_index = min(
            current_index + 1,
            len(DIFFICULTY_LEVELS) - 1
        )

    elif score < WEAK_SCORE:
        next_index = max(
            current_index - 1,
            0
        )

    else:
        next_index = current_index

    return DIFFICULTY_LEVELS[next_index]


# ==========================================
# 3. EVALUATION CONFIGURATION
# ==========================================

CATEGORIES = [
    "technical_accuracy",
    "problem_solving",
    "communication",
    "relevance"
]

CATEGORY_WEIGHTS = {
    "technical_accuracy": 0.40,
    "problem_solving": 0.25,
    "communication": 0.20,
    "relevance": 0.15
}


# ==========================================
# 4. SCORE HELPERS
# ==========================================

def safe_score(value, default=0):

    try:

        score = float(value)

        if score != score:
            return default

        if score in (float("inf"), float("-inf")):
            return default

        return round(max(0, min(10, score)), 2)

    except (ValueError, TypeError):

        return default


def calculate_weighted_score(category_scores):

    total = 0

    for category, weight in CATEGORY_WEIGHTS.items():

        score = safe_score(
            category_scores.get(category, 0)
        )

        total += score * weight

    return round(total, 2)


def get_readiness(score):

    if score >= 9:
        return "Excellent"

    elif score >= 8:
        return "Strong"

    elif score >= 7:
        return "Good"

    elif score >= 5:
        return "Developing"

    return "Needs Improvement"


def normalize_text_list(value):

    if not isinstance(value, list):
        return []

    return list(dict.fromkeys(
        item.strip()
        for item in value
        if isinstance(item, str) and item.strip()
    ))


# ==========================================
# 5. EVALUATION NORMALIZATION
# ==========================================

def normalize_evaluation(evaluation):

    if not isinstance(evaluation, dict):
        evaluation = {}

    category_scores = {}

    for category in CATEGORIES:

        category_scores[category] = safe_score(
            evaluation.get(category, 0)
        )

    overall_score = calculate_weighted_score(
        category_scores
    )

    return {

        **evaluation,

        **category_scores,

        "overall_score": overall_score,

        "strengths": normalize_text_list(
            evaluation.get("strengths", [])
        ),

        "weaknesses": normalize_text_list(
            evaluation.get("weaknesses", [])
        ),

        "missing_points": normalize_text_list(
            evaluation.get("missing_points", [])
        ),

        "improved_answer": (
            evaluation.get("improved_answer", "")
            if isinstance(evaluation.get("improved_answer", ""), str)
            else ""
        ),

        "feedback": (
            evaluation.get("feedback", "")
            if isinstance(evaluation.get("feedback", ""), str)
            else ""
        )

    }


# ==========================================
# 6. PERSISTENT SESSION MANAGEMENT
# ==========================================

def serialize_interview_session(session_id):

    session = interview_sessions.get(session_id)

    if not session:
        raise ValueError("Interview session not found.")

    return copy.deepcopy(session)


def restore_interview_session(session_id, session_data):

    if isinstance(session_data, str):

        try:
            session_data = json.loads(session_data)

        except json.JSONDecodeError:
            raise ValueError(
                "Saved interview session contains invalid JSON."
            )

    if not isinstance(session_data, dict):
        raise ValueError("Invalid interview session data.")

    if session_data.get("session_id") != session_id:
        raise ValueError("Session ID does not match saved session.")

    required_fields = [
        "session_id",
        "job_role",
        "experience_level",
        "questions",
        "current_question_index",
        "current_question_data",
        "answers",
        "status"
    ]

    for field in required_fields:

        if field not in session_data:
            raise ValueError(
                f"Saved session is missing required field: {field}"
            )

    if session_data["status"] != "in_progress":
        raise ValueError(
            "Only active interviews can be restored."
        )

    if not isinstance(session_data["questions"], list):
        raise ValueError("Invalid saved interview questions.")

    if not isinstance(session_data["answers"], list):
        raise ValueError("Invalid saved interview answers.")

    if not session_data["current_question_data"]:
        raise ValueError(
            "Saved session does not contain an active question."
        )

    session = copy.deepcopy(session_data)

    session.setdefault("current_question_type", "main")
    session.setdefault("current_follow_up_number", 0)
    session.setdefault("follow_up_count_for_current", 0)
    session.setdefault("final_report", None)
    session.setdefault("resume_analysis", {})
    session.setdefault("current_difficulty", "Medium")
    session.setdefault(
        "next_difficulty",
        session["current_difficulty"]
    )
    session.setdefault("difficulty_history", [])

    interview_sessions[session_id] = session

    return session


def restore_session_if_needed(session_id, session_data):

    existing_session = interview_sessions.get(session_id)

    if existing_session:
        return existing_session

    return restore_interview_session(
        session_id,
        session_data
    )


# ==========================================
# 7. GET MAIN QUESTION
# ==========================================

def get_main_question(session, question_index=None):

    if question_index is None:
        question_index = session["current_question_index"]

    if question_index < 0:
        return None

    if question_index >= len(session["questions"]):
        return None

    return session["questions"][question_index]


# ==========================================
# 8. GET CURRENT QUESTION
# ==========================================

def get_current_question(session):

    return session.get("current_question_data")


# ==========================================
# 9. START INTERVIEW
# ==========================================

def start_interview(
    resume_analysis,
    job_role,
    experience_level,
    number_of_questions=8
):

    question_data = generate_interview_questions(
        resume_analysis=resume_analysis,
        job_role=job_role,
        experience_level=experience_level,
        number_of_questions=number_of_questions
    )

    questions = question_data.get("questions", [])

    if not questions:
        raise ValueError(
            "No interview questions were generated."
        )

    session_id = str(uuid.uuid4())

    first_question = questions[0]

    initial_difficulty = first_question.get(
        "difficulty", "Medium"
    )

    if initial_difficulty not in DIFFICULTY_LEVELS:
        initial_difficulty = "Medium"

    first_question["difficulty"] = initial_difficulty
    first_question["question_number"] = 1

    session = {

        "session_id": session_id,

        "job_role": job_role,

        "experience_level": experience_level,

        "resume_analysis": resume_analysis,

        "questions": questions,

        "current_question_index": 0,

        "current_question_data": {
            **first_question,
            "is_follow_up": False,
            "follow_up_number": None,
            "main_question_number": 1
        },

        "current_question_type": "main",

        "current_follow_up_number": 0,

        "follow_up_count_for_current": 0,

        "answers": [],

        "status": "in_progress",

        "final_report": None,

        "current_difficulty": initial_difficulty,

        "next_difficulty": initial_difficulty,

        "difficulty_history": [
            {
                "question_number": 1,
                "difficulty": initial_difficulty,
                "reason": "Initial interview difficulty."
            }
        ]
    }

    interview_sessions[session_id] = session

    return {

        "session_id": session_id,

        "message": "Interview started successfully.",

        "total_questions": len(questions),

        "current_question_number": 1,

        "main_question_number": 1,

        "question": first_question["question"],

        "next_question": first_question["question"],

        "is_follow_up": False,

        "follow_up_number": None,

        "question_type": "main",

        "difficulty": initial_difficulty,

        "status": "in_progress"

    }


# ==========================================
# 10. EVALUATE CURRENT ANSWER
# ==========================================

def evaluate_current_answer(session, candidate_answer):

    current_question = get_current_question(session)

    if not current_question:
        raise ValueError(
            "No active interview question found."
        )

    evaluation = evaluate_answer(

        question=current_question.get("question", ""),

        candidate_answer=candidate_answer,

        job_role=session["job_role"],

        evaluation_points=current_question.get(
            "evaluation_points", []
        )

    )

    return normalize_evaluation(evaluation)


# ==========================================
# 11. RECORD ANSWER
# ==========================================

def record_answer(
    session,
    candidate_answer,
    evaluation,
    question_data
):

    answer_record = {

        "question": question_data.get("question", ""),

        "candidate_answer": candidate_answer,

        "evaluation": evaluation,

        "is_follow_up": question_data.get(
            "is_follow_up", False
        ),

        "question_type": (
            "follow_up"
            if question_data.get("is_follow_up", False)
            else "main"
        ),

        "main_question_number": question_data.get(
            "main_question_number",
            question_data.get("question_number")
        ),

        "follow_up_number": question_data.get(
            "follow_up_number"
        ),

        "follow_up_reason": question_data.get(
            "reason", ""
        ),

        "difficulty": question_data.get(
            "difficulty", "Medium"
        )

    }

    session["answers"].append(answer_record)

    return answer_record


# ==========================================
# 12. GET PREVIOUS FOLLOW-UPS
# ==========================================

def get_previous_follow_ups(
    session,
    main_question_number
):

    previous_follow_ups = []

    for answer in session["answers"]:

        if (
            answer.get("is_follow_up")
            and answer.get("main_question_number")
            == main_question_number
        ):

            previous_follow_ups.append(
                answer.get("question", "")
            )

    current_question = session.get(
        "current_question_data"
    )

    if (
        current_question
        and current_question.get("is_follow_up")
        and current_question.get("main_question_number")
        == main_question_number
    ):

        current_text = current_question.get("question", "")

        if current_text not in previous_follow_ups:
            previous_follow_ups.append(current_text)

    return previous_follow_ups


# ==========================================
# 13. GENERATE DYNAMIC FOLLOW-UP
# ==========================================

def try_generate_follow_up(
    session,
    candidate_answer,
    evaluation,
    main_question
):

    follow_up_count = session.get(
        "follow_up_count_for_current", 0
    )

    if follow_up_count >= MAX_FOLLOW_UPS:
        return None

    next_follow_up_number = follow_up_count + 1

    main_question_number = main_question.get(
        "question_number",
        session["current_question_index"] + 1
    )

    previous_follow_ups = get_previous_follow_ups(
        session,
        main_question_number
    )

    follow_up = generate_follow_up_question(

        main_question=main_question["question"],

        candidate_answer=candidate_answer,

        evaluation=evaluation,

        job_role=session["job_role"],

        experience_level=session["experience_level"],

        follow_up_number=next_follow_up_number,

        previous_follow_ups=previous_follow_ups

    )

    if not follow_up:
        return None

    return {

        "question_number": main_question_number,

        "category": main_question.get(
            "category", "Technical"
        ),

        "difficulty": main_question.get(
            "difficulty", "Medium"
        ),

        "question": follow_up["question"],

        "evaluation_points": follow_up.get(
            "evaluation_points", []
        ),

        "is_follow_up": True,

        "follow_up_number": next_follow_up_number,

        "main_question_number": main_question_number,

        "reason": follow_up.get("reason", "")

    }


# ==========================================
# 14. PREPARE PREVIOUS QUESTION CONTEXT
# ==========================================

def get_previous_main_question_context(session):

    previous_questions = []
    previous_answers = []

    for answer in session["answers"]:

        if answer.get("is_follow_up", False):
            continue

        previous_questions.append(
            answer.get("question", "")
        )

        previous_answers.append({

            "question": answer.get("question", ""),

            "answer": answer.get("candidate_answer", ""),

            "score": answer.get(
                "evaluation", {}
            ).get("overall_score", 0)

        })

    return previous_questions, previous_answers


# ==========================================
# 15. PREPARE NEXT MAIN QUESTION
# ==========================================

def prepare_next_main_question(session):

    session["current_question_index"] += 1

    session["follow_up_count_for_current"] = 0
    session["current_follow_up_number"] = 0

    next_index = session["current_question_index"]

    if next_index >= len(session["questions"]):
        return None

    question_number = next_index + 1

    difficulty = session.get(
        "next_difficulty", "Medium"
    )

    if difficulty not in DIFFICULTY_LEVELS:
        difficulty = "Medium"

    previous_questions, previous_answers = (
        get_previous_main_question_context(session)
    )

    try:

        next_question = generate_adaptive_question(

            resume_analysis=session.get(
                "resume_analysis", {}
            ),

            job_role=session["job_role"],

            experience_level=session["experience_level"],

            difficulty=difficulty,

            question_number=question_number,

            previous_questions=previous_questions,

            previous_answers=previous_answers

        )

        if not isinstance(next_question, dict):
            raise ValueError(
                "Adaptive generator returned invalid question data."
            )

        if not next_question.get("question"):
            raise ValueError(
                "Adaptive generator returned an empty question."
            )

    except Exception as error:

        print(
            f"Adaptive question generation failed: {error}"
        )

        next_question = dict(
            session["questions"][next_index]
        )

        next_question["difficulty"] = difficulty

    next_question["question_number"] = question_number
    next_question["is_follow_up"] = False
    next_question["follow_up_number"] = None
    next_question["main_question_number"] = question_number

    session["questions"][next_index] = next_question

    session["current_question_data"] = next_question

    session["current_question_type"] = "main"

    session["current_difficulty"] = difficulty
    session["next_difficulty"] = difficulty

    session.setdefault("difficulty_history", []).append({

        "question_number": question_number,

        "difficulty": difficulty,

        "reason": (
            "Difficulty selected using previous "
            "main-question performance."
        )

    })

    return next_question


# ==========================================
# 16. UPDATE NEXT QUESTION DIFFICULTY
# ==========================================

def update_next_difficulty(
    session,
    evaluation,
    main_question
):

    score = safe_score(
        evaluation.get("overall_score", 0)
    )

    current_difficulty = main_question.get(
        "difficulty",
        session.get("current_difficulty", "Medium")
    )

    if current_difficulty not in DIFFICULTY_LEVELS:
        current_difficulty = "Medium"

    new_difficulty = adjust_difficulty(
        current_difficulty,
        score
    )

    session["next_difficulty"] = new_difficulty

    current_index = DIFFICULTY_LEVELS.index(
        current_difficulty
    )

    next_index = DIFFICULTY_LEVELS.index(
        new_difficulty
    )

    if next_index > current_index:
        change = "increased"

    elif next_index < current_index:
        change = "decreased"

    else:
        change = "maintained"

    return {

        "previous_difficulty": current_difficulty,

        "next_difficulty": new_difficulty,

        "score": score,

        "change": change

    }


# ==========================================
# 17. BUILD SUBMISSION RESPONSE
# ==========================================

def build_submission_response(
    session,
    evaluation,
    completed=False,
    difficulty_update=None
):

    total_questions = len(session["questions"])

    if completed:

        final_report = generate_final_report(session)

        session["final_report"] = final_report

        session["status"] = "completed"

        return {

            "status": "completed",

            "message": "Interview completed successfully.",

            "evaluation": evaluation,

            "total_questions": total_questions,

            "questions_answered": final_report.get(
                "questions_answered", total_questions
            ),

            "total_answers_including_follow_ups": len(
                session["answers"]
            ),

            "final_report": final_report,

            "difficulty_update": difficulty_update

        }

    next_question = get_current_question(session)

    is_follow_up = next_question.get(
        "is_follow_up", False
    )

    return {

        "status": "in_progress",

        "message": (
            "Follow-up question generated."
            if is_follow_up
            else "Answer evaluated successfully."
        ),

        "evaluation": evaluation,

        "next_question": next_question["question"],

        "question": next_question["question"],

        "current_question_number": (
            session["current_question_index"] + 1
        ),

        "main_question_number": (
            session["current_question_index"] + 1
        ),

        "total_questions": total_questions,

        "is_follow_up": is_follow_up,

        "question_type": (
            "follow_up" if is_follow_up else "main"
        ),

        "follow_up_number": next_question.get(
            "follow_up_number"
        ),

        "follow_up_limit": MAX_FOLLOW_UPS,

        "follow_up_count": session.get(
            "follow_up_count_for_current", 0
        ),

        "difficulty": next_question.get(
            "difficulty",
            session.get("current_difficulty", "Medium")
        ),

        "difficulty_update": difficulty_update

    }


# ==========================================
# 18. SUBMIT ANSWER
# ==========================================

def submit_answer(session_id, candidate_answer):

    session = interview_sessions.get(session_id)

    if not session:
        raise ValueError(
            "Interview session not found or expired."
        )

    if session.get("status") != "in_progress":
        raise ValueError(
            "This interview is not currently active."
        )

    if not isinstance(candidate_answer, str):
        raise ValueError(
            "Candidate answer must be text."
        )

    if not candidate_answer.strip():
        raise ValueError(
            "Candidate answer cannot be empty."
        )

    current_question = get_current_question(session)

    if not current_question:
        raise ValueError(
            "No active question is available."
        )

    current_question = dict(current_question)

    is_follow_up_answer = current_question.get(
        "is_follow_up", False
    )

    main_question = get_main_question(
        session,
        session["current_question_index"]
    )

    if not main_question:
        raise ValueError(
            "Original main question could not be found."
        )

    # Evaluate answer.

    evaluation = evaluate_current_answer(
        session,
        candidate_answer
    )

    # Record answer.

    record_answer(
        session=session,
        candidate_answer=candidate_answer,
        evaluation=evaluation,
        question_data=current_question
    )

    difficulty_update = None

    # ======================================
    # CASE 1: MAIN QUESTION ANSWER
    # ======================================

    if not is_follow_up_answer:

        difficulty_update = update_next_difficulty(
            session,
            evaluation,
            main_question
        )

        follow_up = try_generate_follow_up(

            session=session,

            candidate_answer=candidate_answer,

            evaluation=evaluation,

            main_question=main_question

        )

        if follow_up:

            session["follow_up_count_for_current"] = 1
            session["current_follow_up_number"] = 1

            session["current_question_data"] = follow_up
            session["current_question_type"] = "follow_up"

            return build_submission_response(
                session=session,
                evaluation=evaluation,
                difficulty_update=difficulty_update
            )

        next_question = prepare_next_main_question(session)

        if next_question is None:

            return build_submission_response(
                session=session,
                evaluation=evaluation,
                completed=True,
                difficulty_update=difficulty_update
            )

        return build_submission_response(
            session=session,
            evaluation=evaluation,
            difficulty_update=difficulty_update
        )

    # ======================================
    # CASE 2: FOLLOW-UP ANSWER
    # ======================================

    follow_up = try_generate_follow_up(

        session=session,

        candidate_answer=candidate_answer,

        evaluation=evaluation,

        main_question=main_question

    )

    if follow_up:

        follow_up_number = follow_up["follow_up_number"]

        session["follow_up_count_for_current"] = follow_up_number
        session["current_follow_up_number"] = follow_up_number

        session["current_question_data"] = follow_up
        session["current_question_type"] = "follow_up"

        return build_submission_response(
            session=session,
            evaluation=evaluation
        )

    next_question = prepare_next_main_question(session)

    if next_question is None:

        return build_submission_response(
            session=session,
            evaluation=evaluation,
            completed=True
        )

    return build_submission_response(
        session=session,
        evaluation=evaluation
    )


# ==========================================
# 19. FINAL REPORT GENERATION
# ==========================================

def generate_final_report(session):

    answers = session.get("answers", [])

    main_questions = session.get("questions", [])

    if not answers:

        return {

            "job_role": session.get("job_role"),

            "experience_level": session.get(
                "experience_level"
            ),

            "total_questions": len(main_questions),

            "questions_answered": 0,

            "total_answers_including_follow_ups": 0,

            "follow_up_answers": 0,

            "overall_score": 0,

            "readiness": "Needs Improvement",

            "category_scores": {
                category: 0
                for category in CATEGORIES
            },

            "strengths": [],

            "weaknesses": [],

            "missing_points": [],

            "recommendations": [],

            "question_analysis": [],

            "answers_and_evaluations": [],

            "difficulty_history": session.get(
                "difficulty_history", []
            ),

            "message": "No answers were submitted."

        }

    # --------------------------------------
    # GROUP ANSWERS BY MAIN QUESTION
    # --------------------------------------

    question_groups = {}

    for answer in answers:

        question_number = answer.get(
            "main_question_number"
        )

        if question_number is None:
            continue

        question_groups.setdefault(
            question_number, []
        ).append(answer)

    # --------------------------------------
    # CALCULATE SCORES PER MAIN QUESTION
    # --------------------------------------

    question_group_scores = []

    for question_number, group_answers in question_groups.items():

        group_category_scores = {}

        for category in CATEGORIES:

            scores = []

            for answer in group_answers:

                evaluation = answer.get("evaluation", {})

                scores.append(
                    safe_score(evaluation.get(category, 0))
                )

            group_category_scores[category] = round(
                sum(scores) / len(scores),
                2
            ) if scores else 0

        group_overall_score = calculate_weighted_score(
            group_category_scores
        )

        question_group_scores.append({

            "main_question_number": question_number,

            "overall_score": group_overall_score,

            "category_scores": group_category_scores

        })

    # --------------------------------------
    # FINAL CATEGORY SCORES
    # --------------------------------------

    total_main_questions_answered = len(
        question_group_scores
    )

    category_scores = {}

    for category in CATEGORIES:

        category_total = sum(
            group["category_scores"][category]
            for group in question_group_scores
        )

        category_scores[category] = round(
            category_total / total_main_questions_answered,
            2
        ) if total_main_questions_answered else 0

    overall_score = calculate_weighted_score(
        category_scores
    )

    # --------------------------------------
    # COLLECT FEEDBACK
    # --------------------------------------

    strengths = []
    weaknesses = []
    missing_points = []

    question_analysis = []

    for index, answer in enumerate(answers, start=1):

        evaluation = answer.get("evaluation", {})

        strengths.extend(
            evaluation.get("strengths", [])
        )

        weaknesses.extend(
            evaluation.get("weaknesses", [])
        )

        missing_points.extend(
            evaluation.get("missing_points", [])
        )

        question_analysis.append({

            "answer_number": index,

            "question": answer.get("question", ""),

            "candidate_answer": answer.get(
                "candidate_answer", ""
            ),

            "is_follow_up": answer.get(
                "is_follow_up", False
            ),

            "question_type": answer.get(
                "question_type", "main"
            ),

            "main_question_number": answer.get(
                "main_question_number"
            ),

            "follow_up_number": answer.get(
                "follow_up_number"
            ),

            "follow_up_reason": answer.get(
                "follow_up_reason", ""
            ),

            "difficulty": answer.get(
                "difficulty", "Medium"
            ),

            "evaluation": evaluation,

            "overall_score": safe_score(
                evaluation.get("overall_score", 0)
            )

        })

    strengths = list(dict.fromkeys(strengths))
    weaknesses = list(dict.fromkeys(weaknesses))
    missing_points = list(dict.fromkeys(missing_points))

    # --------------------------------------
    # GENERATE RECOMMENDATIONS
    # --------------------------------------

    recommendations = []

    if category_scores["technical_accuracy"] < 7:

        recommendations.append(
            "Improve technical fundamentals and strengthen "
            "your understanding of core concepts."
        )

    if category_scores["problem_solving"] < 7:

        recommendations.append(
            "Practice solving real-world technical problems "
            "and explain your approach step by step."
        )

    if category_scores["communication"] < 7:

        recommendations.append(
            "Improve communication by structuring answers "
            "clearly and providing practical examples."
        )

    if category_scores["relevance"] < 7:

        recommendations.append(
            "Focus on answering the exact question and "
            "connecting your responses to the job role."
        )

    if missing_points:

        recommendations.append(
            "Review the missing concepts identified during "
            "the interview."
        )

    if not recommendations:

        recommendations.append(
            "Continue practicing advanced technical questions "
            "and real-world project discussions."
        )

    # --------------------------------------
    # FINAL COUNTS
    # --------------------------------------

    answered_main_questions = sum(
        1
        for answer in answers
        if not answer.get("is_follow_up", False)
    )

    follow_up_answers = sum(
        1
        for answer in answers
        if answer.get("is_follow_up", False)
    )

    total_answers = len(answers)

    # --------------------------------------
    # FINAL REPORT
    # --------------------------------------

    report = {

        "job_role": session.get("job_role"),

        "experience_level": session.get(
            "experience_level"
        ),

        "total_questions": len(main_questions),

        "questions_answered": answered_main_questions,

        "total_answers_including_follow_ups": total_answers,

        "follow_up_answers": follow_up_answers,

        "overall_score": overall_score,

        "readiness": get_readiness(overall_score),

        "category_scores": category_scores,

        "strengths": strengths,

        "weaknesses": weaknesses,

        "missing_points": missing_points,

        "recommendations": recommendations,

        "question_analysis": question_analysis,

        "answers_and_evaluations": question_analysis,

        "question_group_scores": question_group_scores,

        "difficulty_history": session.get(
            "difficulty_history", []
        ),

        "summary": (
            f"The candidate completed {answered_main_questions} "
            f"main questions and submitted {total_answers} "
            f"answers, including {follow_up_answers} follow-ups. "
            f"The overall interview score is {overall_score}/10."
        )

    }

    return report


# ==========================================
# 20. GET INTERVIEW SESSION
# ==========================================

def get_interview_session(session_id):

    return interview_sessions.get(session_id)


# ==========================================
# 21. DELETE INTERVIEW SESSION
# ==========================================

def delete_interview_session(session_id):

    if session_id in interview_sessions:

        del interview_sessions[session_id]

        return True

    return False