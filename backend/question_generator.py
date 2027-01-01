import os
import json
import re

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

MAX_FOLLOW_UPS = 2

DIFFICULTY_LEVELS = ["Easy", "Medium", "Hard"]


# ==========================================
# 3. JSON RESPONSE PARSER
# ==========================================

def parse_json_response(content):

    if not content:
        raise ValueError("Empty response received from AI model.")

    content = content.strip()

    content = re.sub(
        r"^```(?:json)?\s*",
        "",
        content,
        flags=re.IGNORECASE
    )

    content = re.sub(r"\s*```$", "", content)

    try:
        return json.loads(content)
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{.*\}", content, re.DOTALL)

    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass

    raise ValueError("Could not parse valid JSON from AI response.")


# ==========================================
# 4. MAIN INTERVIEW QUESTION GENERATION
# ==========================================

def generate_interview_questions(
    resume_analysis,
    job_role,
    experience_level,
    number_of_questions=8
):

    if not isinstance(resume_analysis, dict):
        raise ValueError("Resume analysis must be a dictionary.")

    if not job_role or not job_role.strip():
        raise ValueError("Job role is required.")

    if not experience_level or not experience_level.strip():
        raise ValueError("Experience level is required.")

    if not isinstance(number_of_questions, int):
        raise ValueError("Number of questions must be an integer.")

    if number_of_questions < 1 or number_of_questions > 20:
        raise ValueError("Number of questions must be between 1 and 20.")

    prompt = f"""
You are an experienced technical interviewer.

Generate exactly {number_of_questions} interview questions
for the following candidate.

CANDIDATE RESUME ANALYSIS:
{json.dumps(resume_analysis, indent=2)}

JOB ROLE:
{job_role}

EXPERIENCE LEVEL:
{experience_level}

INSTRUCTIONS:

1. Generate questions relevant to the candidate's resume.
2. Focus on skills and technologies relevant to the job role.
3. Include questions that test practical understanding.
4. Include questions about projects mentioned in the resume.
5. Avoid generic questions wherever possible.
6. Adjust question difficulty according to the experience level.
7. Questions should be clear and understandable.
8. Do not generate duplicate questions.
9. Include appropriate evaluation points for every question.
10. Distribute questions across Easy, Medium and Hard
    according to the candidate's experience level.

Return ONLY valid JSON in this exact structure:

{{
    "job_role": "{job_role}",
    "experience_level": "{experience_level}",
    "total_questions": {number_of_questions},
    "questions": [
        {{
            "question_number": 1,
            "category": "Technical",
            "difficulty": "Easy",
            "question": "Your interview question here",
            "evaluation_points": [
                "Expected concept 1",
                "Expected concept 2",
                "Expected concept 3"
            ]
        }}
    ]
}}

The questions array must contain exactly {number_of_questions} questions.
"""

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a professional technical interviewer. "
                    "Return valid JSON only. Do not include markdown."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.2,
        max_tokens=6000
    )

    content = response.choices[0].message.content

    result = parse_json_response(content)

    questions = result.get("questions", [])

    if not isinstance(questions, list):
        raise ValueError("AI returned an invalid questions list.")

    if len(questions) != number_of_questions:
        raise ValueError(
            f"Expected {number_of_questions} questions, "
            f"but received {len(questions)}."
        )

    normalized_questions = []

    for index, question_data in enumerate(questions, start=1):

        if not isinstance(question_data, dict):
            raise ValueError(
                f"Invalid question format at position {index}."
            )

        question_text = question_data.get("question", "").strip()

        if not question_text:
            raise ValueError(f"Question {index} is empty.")

        evaluation_points = question_data.get(
            "evaluation_points", []
        )

        if not isinstance(evaluation_points, list):
            evaluation_points = []

        difficulty = question_data.get("difficulty", "Medium")

        if difficulty not in DIFFICULTY_LEVELS:
            difficulty = "Medium"

        normalized_questions.append({
            "question_number": index,
            "category": question_data.get("category", "Technical"),
            "difficulty": difficulty,
            "question": question_text,
            "evaluation_points": evaluation_points
        })

    return {
        "job_role": job_role,
        "experience_level": experience_level,
        "total_questions": number_of_questions,
        "questions": normalized_questions
    }


# ==========================================
# 5. ADAPTIVE MAIN QUESTION GENERATION
# ==========================================

def generate_adaptive_question(
    resume_analysis,
    job_role,
    experience_level,
    difficulty,
    question_number,
    previous_questions=None,
    previous_answers=None
):
    """
    Generates one new main interview question at the
    difficulty level selected by the interview engine.

    This function is used for adaptive difficulty.

    It does not generate follow-up questions.
    """

    if not isinstance(resume_analysis, dict):
        resume_analysis = {}

    if not job_role or not job_role.strip():
        raise ValueError("Job role is required.")

    if not experience_level or not experience_level.strip():
        raise ValueError("Experience level is required.")

    if difficulty not in DIFFICULTY_LEVELS:
        difficulty = "Medium"

    if previous_questions is None:
        previous_questions = []

    if previous_answers is None:
        previous_answers = []

    prompt = f"""
You are an experienced technical interviewer.

Generate exactly ONE new main interview question.

CANDIDATE RESUME ANALYSIS:
{json.dumps(resume_analysis, indent=2)}

JOB ROLE:
{job_role}

EXPERIENCE LEVEL:
{experience_level}

REQUIRED QUESTION NUMBER:
{question_number}

REQUIRED DIFFICULTY:
{difficulty}

PREVIOUS MAIN QUESTIONS:
{json.dumps(previous_questions, indent=2)}

PREVIOUS CANDIDATE ANSWERS:
{json.dumps(previous_answers, indent=2)}

INSTRUCTIONS:

1. Generate exactly one new main interview question.
2. The question MUST match the required difficulty: {difficulty}.
3. Base the question on the candidate's resume and job role.
4. Avoid repeating previous main questions.
5. Consider previous answers to identify relevant areas
   for further assessment.
6. Do not repeat an already asked question.
7. Keep the question appropriate for the experience level.
8. Include practical and technical evaluation points.
9. Do not generate a follow-up question.
10. Do not generate multiple questions in one response.

DIFFICULTY GUIDELINES:

Easy:
- Fundamental concepts.
- Basic definitions.
- Simple examples.

Medium:
- Practical implementation.
- Technical explanations.
- Problem-solving scenarios.

Hard:
- Advanced technical concepts.
- Complex real-world scenarios.
- Architecture and design decisions.
- Trade-offs and optimization.

Return ONLY valid JSON:

{{
    "question_number": {question_number},
    "category": "Technical",
    "difficulty": "{difficulty}",
    "question": "Your interview question here",
    "evaluation_points": [
        "Expected answer point 1",
        "Expected answer point 2",
        "Expected answer point 3"
    ]
}}
"""

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an adaptive technical interviewer. "
                    "Generate exactly one question at the requested "
                    "difficulty. Return valid JSON only."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.2,
        max_tokens=1500
    )

    result = parse_json_response(
        response.choices[0].message.content
    )

    question_text = result.get("question", "")

    if not isinstance(question_text, str):
        raise ValueError("Invalid adaptive question.")

    question_text = question_text.strip()

    if not question_text:
        raise ValueError("AI generated an empty adaptive question.")

    evaluation_points = result.get("evaluation_points", [])

    if not isinstance(evaluation_points, list):
        evaluation_points = []

    evaluation_points = [
        point.strip()
        for point in evaluation_points
        if isinstance(point, str) and point.strip()
    ]

    returned_difficulty = result.get("difficulty", difficulty)

    if returned_difficulty not in DIFFICULTY_LEVELS:
        returned_difficulty = difficulty

    return {
        "question_number": question_number,
        "category": result.get("category", "Technical"),
        "difficulty": returned_difficulty,
        "question": question_text,
        "evaluation_points": evaluation_points
    }


# ==========================================
# 6. DYNAMIC FOLLOW-UP QUESTION GENERATION
# ==========================================

def generate_follow_up_question(
    main_question,
    candidate_answer,
    evaluation,
    job_role,
    experience_level,
    follow_up_number,
    previous_follow_ups=None
):

    if follow_up_number < 1 or follow_up_number > MAX_FOLLOW_UPS:
        return None

    if not candidate_answer or not candidate_answer.strip():
        return None

    if not main_question:
        return None

    if not isinstance(evaluation, dict):
        evaluation = {}

    if previous_follow_ups is None:
        previous_follow_ups = []

    try:
        overall_score = float(evaluation.get("overall_score", 0))
    except (ValueError, TypeError):
        overall_score = 0

    missing_points = evaluation.get("missing_points", [])

    if not isinstance(missing_points, list):
        missing_points = []

    weaknesses = evaluation.get("weaknesses", [])

    if not isinstance(weaknesses, list):
        weaknesses = []

    if overall_score >= 8 and not missing_points and not weaknesses:
        return None

    prompt = f"""
You are an experienced technical interviewer conducting
a real-time interview.

Your task is to decide whether the candidate needs a
follow-up question based on their actual answer.

INTERVIEW DETAILS:

Job role:
{job_role}

Experience level:
{experience_level}

ORIGINAL MAIN QUESTION:
{main_question}

CANDIDATE'S ACTUAL ANSWER:
{candidate_answer}

EVALUATION OF THE ANSWER:
{json.dumps(evaluation, indent=2)}

PREVIOUS FOLLOW-UP QUESTIONS:
{json.dumps(previous_follow_ups, indent=2)}

FOLLOW-UP NUMBER:
{follow_up_number}

MAXIMUM FOLLOW-UPS ALLOWED:
{MAX_FOLLOW_UPS}

IMPORTANT INSTRUCTIONS:

1. Carefully understand the candidate's actual answer.
2. Generate a follow-up only when it adds meaningful value.
3. Ask about incomplete explanations or missing concepts.
4. Do not generate unnecessary follow-ups.
5. The follow-up MUST refer to something specific in
   the candidate's actual answer.
6. Do not repeat previous follow-up questions.
7. Keep the question relevant to the original main question.
8. Ask only ONE follow-up question.
9. Do not exceed the maximum follow-up limit.
10. Consider the candidate's experience level.

If no meaningful follow-up is required, return
"should_ask_follow_up": false.

Return ONLY valid JSON.

If a follow-up is needed:

{{
    "should_ask_follow_up": true,
    "question": "Your specific follow-up question",
    "evaluation_points": [
        "Expected answer point 1",
        "Expected answer point 2"
    ],
    "reason": "Why this follow-up is necessary"
}}

If a follow-up is not needed:

{{
    "should_ask_follow_up": false,
    "question": "",
    "evaluation_points": [],
    "reason": "No meaningful clarification is required"
}}
"""

    try:

        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an adaptive technical interviewer. "
                        "Ask relevant follow-up questions based only "
                        "on the candidate's actual answer. "
                        "Return valid JSON only."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.2,
            max_tokens=1200
        )

        result = parse_json_response(
            response.choices[0].message.content
        )

        if result.get("should_ask_follow_up", False) is not True:
            return None

        question_text = result.get("question", "")

        if not isinstance(question_text, str):
            return None

        question_text = question_text.strip()

        if not question_text:
            return None

        evaluation_points = result.get("evaluation_points", [])

        if not isinstance(evaluation_points, list):
            evaluation_points = []

        evaluation_points = [
            point.strip()
            for point in evaluation_points
            if isinstance(point, str) and point.strip()
        ]

        reason = result.get("reason", "")

        if not isinstance(reason, str):
            reason = ""

        return {
            "question": question_text,
            "evaluation_points": evaluation_points,
            "reason": reason.strip(),
            "follow_up_number": follow_up_number,
            "is_follow_up": True
        }

    except Exception as error:

        print(f"Follow-up generation failed: {error}")

        return None