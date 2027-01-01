import os
import json

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise RuntimeError("GROQ_API_KEY not found in .env file")

client = OpenAI(
    api_key=api_key,
    base_url="https://api.groq.com/openai/v1"
)


def analyze_resume(resume_text: str) -> dict:

    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {
                "role": "system",
                "content": """
You are an expert technical recruiter and resume analyst.

Analyze the candidate's resume and return valid JSON.

Extract the following information:

1. candidate_name
2. professional_summary
3. education
4. technical_skills
5. work_experience
6. projects
7. certifications
8. languages
9. missing_information

IMPORTANT CLASSIFICATION RULES:

1. Work experience:
   Include only actual employment, internships, and professional work.

2. Projects:
   Include academic projects, personal projects, and portfolio projects.
   Never classify a project as employment.

3. If a project appears under an Experience heading but describes
   a software project rather than employment, classify it as a project.

4. Never invent a company, job title, qualification, or technology.

5. Extract only information explicitly mentioned in the resume.

6. If information is unavailable, use null or an empty list.

7. Group technical skills into relevant categories.

8. Return JSON only, following this structure:

{
  "candidate_name": null,
  "professional_summary": null,
  "education": [],
  "technical_skills": {
    "programming_languages": [],
    "machine_learning": [],
    "deep_learning": [],
    "generative_ai": [],
    "nlp": [],
    "libraries_and_frameworks": [],
    "tools_and_platforms": []
  },
  "work_experience": [],
  "projects": [],
  "certifications": [],
  "languages": [],
  "missing_information": []
}

PROJECT FORMAT:

{
  "project_name": "",
  "description": "",
  "technologies": []
}

WORK EXPERIENCE FORMAT:

{
  "title": "",
  "company": null,
  "description": "",
  "technologies": []
}
"""
            },
            {
                "role": "user",
                "content": resume_text
            }
        ],
        response_format={"type": "json_object"},
        temperature=0.1
    )

    result = response.choices[0].message.content

    return json.loads(result)