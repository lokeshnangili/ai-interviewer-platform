import os
import json
import re
import math

from dotenv import load_dotenv
from openai import OpenAI


# ==========================================
# 1. ENVIRONMENT CONFIGURATION
# ==========================================

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise RuntimeError("GROQ_API_KEY not found in .env file")


# ==========================================
# 2. GROQ API CONFIGURATION
# ==========================================

client = OpenAI(
    api_key=api_key,
    base_url="https://api.groq.com/openai/v1"
)

MODEL_NAME = "openai/gpt-oss-20b"


# ==========================================
# 3. SCORING CONFIGURATION
# ==========================================

CATEGORY_WEIGHTS = {
    "technical_accuracy": 0.40,
    "problem_solving": 0.25,
    "communication": 0.20,
    "relevance": 0.15
}


# ==========================================
# 4. JSON RESPONSE PARSER
# ==========================================

def parse_json_response(result: str) -> dict:

    if not result or not result.strip():
        raise ValueError("AI returned an empty response.")

    result = result.strip()

    result = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        result,
        flags=re.IGNORECASE
    ).strip()

    try:
        parsed = json.loads(result)

    except json.JSONDecodeError:

        start = result.find("{")
        end = result.rfind("}")

        if start == -1 or end == -1:
            raise ValueError("AI did not return valid JSON.")

        parsed = json.loads(result[start:end + 1])

    if not isinstance(parsed, dict):
        raise ValueError("AI evaluation must be a JSON object.")

    return parsed


# ==========================================
# 5. SCORE VALIDATION
# ==========================================

def validate_score(value, field_name):

    if isinstance(value, bool):
        raise ValueError(
            f"Invalid score returned for {field_name}."
        )

    try:
        score = float(value)

    except (TypeError, ValueError):

        raise ValueError(
            f"Invalid score returned for {field_name}: {value}"
        )

    if not math.isfinite(score) or not 0 <= score <= 10:

        raise ValueError(
            f"Score for {field_name} must be between 0 and 10."
        )

    return round(score, 2)


# ==========================================
# 6. WEIGHTED SCORE CALCULATION
# ==========================================

def calculate_weighted_score(category_scores):

    total_score = 0

    for category, weight in CATEGORY_WEIGHTS.items():

        score = validate_score(
            category_scores.get(category, 0),
            category
        )

        total_score += score * weight

    return round(total_score, 2)


# ==========================================
# 7. FEEDBACK NORMALIZATION
# ==========================================

def normalize_feedback_list(value):

    if not isinstance(value, list):
        return []

    return [
        str(item).strip()
        for item in value
        if item is not None and str(item).strip()
    ]


def normalize_evaluation_fields(evaluation):

    evaluation["strengths"] = normalize_feedback_list(
        evaluation.get("strengths", [])
    )

    evaluation["weaknesses"] = normalize_feedback_list(
        evaluation.get("weaknesses", [])
    )

    evaluation["missing_points"] = normalize_feedback_list(
        evaluation.get("missing_points", [])
    )

    evaluation["improved_answer"] = str(
        evaluation.get("improved_answer", "") or ""
    ).strip()

    evaluation["feedback"] = str(
        evaluation.get("feedback", "") or ""
    ).strip()

    return evaluation


# ==========================================
# 8. ANSWER EVALUATION FUNCTION
# ==========================================

def evaluate_answer(
    question: str,
    candidate_answer: str,
    job_role: str,
    evaluation_points: list
) -> dict:

    if not candidate_answer or not candidate_answer.strip():
        raise ValueError("Candidate answer cannot be empty.")

    if not question or not question.strip():
        raise ValueError("Interview question cannot be empty.")

    if not isinstance(evaluation_points, list):
        evaluation_points = []

    expected_points = json.dumps(
        evaluation_points,
        ensure_ascii=False
    )

    prompt = f"""
You are a strict but fair technical interviewer.

Evaluate ONE candidate answer to ONE specific interview question.

Your evaluation must be accurate, objective, and appropriate
for the candidate's experience level.

IMPORTANT EVALUATION RULES:

1. Evaluate only the current interview question.
2. Understand what the question is asking before scoring.
3. Use the expected evaluation points as a reference.
4. Do not introduce unrelated technologies or concepts.
5. Do not penalize candidates for missing unrelated concepts.
6. Do not copy missing points from previous questions.
7. Do not assume knowledge that the candidate has not demonstrated.
8. Give credit for technically correct alternative explanations.
9. Be fair to freshers.
10. Do not reward long answers simply because they are long.
11. Explain technical mistakes precisely.
12. Recognize correct parts of partially correct answers.
13. Do not invent candidate experience or skills.

CANDIDATE INFORMATION:

Job Role:
{job_role}

INTERVIEW QUESTION:
{question}

CANDIDATE ANSWER:
{candidate_answer}

EXPECTED EVALUATION POINTS:
{expected_points}


SCORING CATEGORIES:

1. TECHNICAL ACCURACY — 40%

Evaluate whether the candidate understands the technical
concepts required by this question.

2. PROBLEM SOLVING — 25%

Evaluate logical reasoning, problem analysis, and the
candidate's approach to the specific problem.

For theoretical questions, evaluate logical understanding.
Do not demand practical examples unless appropriate.

3. COMMUNICATION — 20%

Evaluate clarity, structure, and understandable explanations.

Do not heavily penalize minor grammar mistakes.

4. RELEVANCE — 15%

Evaluate whether the candidate actually answered the question.

Unrelated answers must receive low relevance scores.


SCORING GUIDELINES:

0-2: Incorrect, irrelevant, or almost no understanding.
3-4: Limited understanding with major gaps.
5-6: Basic understanding with missing details.
7-8: Good understanding with minor gaps.
9-10: Excellent and technically accurate explanation.


FEEDBACK REQUIREMENTS:

STRENGTHS:
Mention only concepts correctly explained by the candidate.

WEAKNESSES:
Mention specific mistakes or gaps.

MISSING POINTS:
Mention important concepts directly related to the question.

IMPROVED ANSWER:
Provide a technically correct sample answer suitable
for the candidate's experience level.

FEEDBACK:
Provide short, constructive advice for improving this answer.


OUTPUT REQUIREMENTS:

Return valid JSON only.

Use exactly this structure:

{{
    "technical_accuracy": 0,
    "problem_solving": 0,
    "communication": 0,
    "relevance": 0,
    "overall_score": 0,
    "strengths": [],
    "weaknesses": [],
    "missing_points": [],
    "improved_answer": "",
    "feedback": ""
}}

All category scores must be numeric values between 0 and 10.

The overall_score will be recalculated by the application.
Do not include Markdown or explanations outside the JSON.
"""


    # ==========================================
    # 9. CALL GROQ API
    # ==========================================

    try:

        response = client.chat.completions.create(

            model=MODEL_NAME,

            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a question-specific technical "
                        "interview evaluator. Evaluate only the "
                        "current question and answer. "
                        "Return valid JSON only."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],

            temperature=0.1,

            max_tokens=3000

        )

        result = response.choices[0].message.content

        evaluation = parse_json_response(result)


        # ==========================================
        # 10. VALIDATE CATEGORY SCORES
        # ==========================================

        for category in CATEGORY_WEIGHTS:

            evaluation[category] = validate_score(
                evaluation.get(category),
                category
            )


        # ==========================================
        # 11. CALCULATE WEIGHTED SCORE
        # ==========================================

        evaluation["overall_score"] = calculate_weighted_score(
            evaluation
        )


        # ==========================================
        # 12. NORMALIZE FEEDBACK
        # ==========================================

        evaluation = normalize_evaluation_fields(
            evaluation
        )


        # ==========================================
        # 13. RETURN FINAL EVALUATION
        # ==========================================

        return evaluation


    except Exception as error:

        print("\n========== ANSWER EVALUATION ERROR ==========")

        print(type(error).__name__, str(error))

        print("=============================================\n")

        raise