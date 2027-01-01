# 🤖 AI Interviewer Platform

An AI-powered interview platform that simulates real technical interviews by analyzing candidate resumes, generating personalized interview questions, evaluating answers, and providing detailed performance reports.

The platform uses Generative AI to create an interactive interview experience for candidates preparing for technical roles.

---

## 🚀 Live Demo

**Try the application here:**

👉 [Launch AI Interviewer Platform](https://ai-interviewer-platform-crnbzyvkg5qv6cxedthsko.streamlit.app/)

### 🔗 Project Links

| Resource | Link |
|---|---|
| Live Application | [AI Interviewer](https://ai-interviewer-platform-crnbzyvkg5qv6cxedthsko.streamlit.app/) |
| Backend API | [Render Backend](https://ai-interviewer-platform-wsle.onrender.com) |
| API Documentation | [Swagger UI](https://ai-interviewer-platform-wsle.onrender.com/docs) |
| GitHub Repository | [Source Code](https://github.com/lokeshnangili/ai-interviewer-platform) |

---

## 📌 Project Overview

Preparing for technical interviews can be challenging, especially for freshers who may not have access to regular mock interviews or personalized feedback.

This project addresses that problem by providing an AI-powered interview environment.

Candidates can upload their resumes, select their target job role, answer personalized technical questions, and receive AI-generated feedback and performance reports.

The system evaluates candidate responses and generates follow-up questions to make the interview more interactive.

### 🎯 Main Objectives

- Automate technical interview practice.
- Analyze candidate resumes.
- Generate personalized interview questions.
- Evaluate answers using Generative AI.
- Generate dynamic follow-up questions.
- Provide performance scores and improvement suggestions.
- Help candidates identify their technical knowledge gaps.

---

## ✨ Key Features

### 1. Resume Upload and Parsing
- Upload a candidate's resume.
- Extract relevant resume information.
- Identify educational qualifications, skills, projects, and experience.
- Generate a structured resume profile.

### 2. AI Resume Analysis
- Analyze the candidate's technical background.
- Identify relevant skills and experience.
- Use extracted information to personalize interview questions.

### 3. Personalized Interview Questions
- Generate technical questions based on the candidate's resume.
- Consider the selected job role and experience level.
- Generate questions relevant to the candidate's skills.

### 4. AI Answer Evaluation
- Evaluate candidate answers using a Generative AI model.
- Provide scores and feedback.
- Identify missing technical concepts.
- Highlight strengths and areas for improvement.

### 5. Dynamic Follow-up Questions
- Generate additional questions based on previous answers.
- Make the interview more interactive.
- Explore the candidate's understanding in greater depth.

### 6. Adaptive Interview Experience
- Support an interview flow designed around question difficulty.
- Display the interview's difficulty progression.

*Note: Further testing is required to fully validate automatic difficulty adaptation.*

### 7. Voice Interview Interface
- Provides a microphone-based interview interface.
- Designed to support voice-based answers and speech recognition.

*Note: End-to-end voice transcription should be tested separately before treating it as a fully verified feature.*

### 8. Performance Report
- Overall interview score.
- Question-wise evaluation.
- Candidate strengths.
- Areas requiring improvement.
- Missing technical concepts.
- Interview readiness assessment.

### 9. Interview History
- Store interview records.
- View previous interview sessions.
- Track completed and ongoing interviews.

---

## 🏗️ System Architecture

The application follows a frontend-backend architecture.

```text
                 CANDIDATE
                     |
                     |
                     v
          STREAMLIT FRONTEND
          (User Interface)
                     |
                     |
                     v
              FASTAPI BACKEND
           (Application Logic)
                     |
          +----------+----------+
          |          |          |
          v          v          v
     RESUME       QUESTION    ANSWER
     PARSER       GENERATOR   EVALUATOR
          |          |          |
          +----------+----------+
                     |
                     v
                GROQ API
             (LLM Inference)
                     |
                     v
              AI-GENERATED
              QUESTIONS
              AND FEEDBACK
                     |
                     v
              POSTGRESQL DB
              (Data Storage)
                     |
                     v
             FINAL INTERVIEW
                 REPORT
```

### Architecture Explanation

**Frontend – Streamlit**

The frontend provides the interface where candidates upload resumes, enter their information, answer interview questions, and view their reports.

**Backend – FastAPI**

The backend handles application logic, processes requests, coordinates the different modules, and communicates with the database and AI service.

**AI Layer – Groq**

Groq provides access to language models that generate interview questions, evaluate answers, and create feedback.

**Database – PostgreSQL**

PostgreSQL stores candidate information, resume profiles, interview sessions, questions, and answers.

---

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Streamlit | Frontend application |
| FastAPI | Backend API framework |
| Groq API | Large Language Model inference |
| OpenAI Python SDK | API-compatible client used to communicate with Groq |
| PostgreSQL | Relational database |
| SQLAlchemy | Database ORM |
| Pydantic | Data validation |
| Uvicorn | ASGI server |
| Docker | Backend containerization |
| Render | Backend deployment |
| Streamlit Community Cloud | Frontend deployment |
| Git | Version control |
| GitHub | Source code hosting |
| Whisper / Speech Recognition | Voice-interview capability, subject to end-to-end verification |

---

## 🔄 How the Application Works

### Step 1: Candidate Registration

The candidate enters basic information such as:

- Name
- Target job role
- Experience level

### Step 2: Resume Upload

The candidate uploads a resume.

The resume parser extracts text and relevant information from the uploaded document.

### Step 3: Resume Analysis

The extracted information is processed to identify:

- Technical skills
- Education
- Projects
- Work experience
- Relevant technologies

The information is organized into a structured resume profile.

### Step 4: Interview Question Generation

The application uses the candidate's resume, selected job role, and experience level to generate personalized technical questions.

### Step 5: Candidate Answers

The candidate answers questions through the interview interface.

### Step 6: AI Answer Evaluation

The answer evaluator sends the candidate's response to the language model for assessment.

The system generates feedback based on the response.

### Step 7: Follow-up Questions

The application can generate follow-up questions based on previous answers.

This helps assess the candidate's understanding beyond basic definitions.

### Step 8: Final Performance Report

After the interview, the application generates a report containing:

- Overall score
- Individual question scores
- Strengths
- Weaknesses
- Missing concepts
- Improvement suggestions
- Interview readiness

### Step 9: Interview History

Interview records are stored in PostgreSQL and can be viewed through the application.

---

## 🧠 Generative AI Integration

The project integrates a language model through the Groq API.

The OpenAI Python SDK is used as an API-compatible client to communicate with the Groq service.

The language model supports several important operations:

1. Generating personalized interview questions.
2. Evaluating candidate responses.
3. Identifying missing technical concepts.
4. Generating follow-up questions.
5. Producing interview feedback.

### Why Generative AI?

Traditional rule-based systems depend on predefined questions and fixed answers.

Generative AI makes it possible to create more flexible questions and evaluate natural-language responses contextually.

---

## 🗄️ Database Architecture

The application uses PostgreSQL for persistent relational data storage and SQLAlchemy for database operations.

The database includes the following tables:

| Table | Purpose |
|---|---|
| candidates | Stores candidate information |
| resume_profiles | Stores extracted and structured resume information |
| interviews | Stores interview records |
| interview_sessions | Stores interview session information |
| interview_questions | Stores generated interview questions |
| interview_answers | Stores candidate responses and evaluation information |

### Why PostgreSQL?

PostgreSQL provides structured data storage and supports relationships between different application entities.

### Why SQLAlchemy?

SQLAlchemy allows Python code to interact with database tables using ORM models instead of writing every database operation manually.

---

## 📁 Project Structure

The repository is organized into frontend, backend, and database components.

```text
ai-interviewer-platform/
│
├── backend/
│   ├── main.py
│   ├── resume_parser.py
│   ├── resume_analyzer.py
│   ├── question_generator.py
│   ├── evaluator.py
│   └── interview-related modules
│
├── frontend/
│   └── app.py
│
├── database/
│
├── uploads/
│
├── requirements.txt
├── Dockerfile
├── .dockerignore
├── .gitignore
└── README.md
```

*Note: This is a simplified representation of the project structure. Additional files and modules may exist in the repository.*

---

## 🌐 Deployment Architecture

The application is deployed using separate frontend and backend services.

### Frontend Deployment

**Platform:** Streamlit Community Cloud

The Streamlit frontend is connected to the GitHub repository.

Live application:

https://ai-interviewer-platform-crnbzyvkg5qv6cxedthsko.streamlit.app/

### Backend Deployment

**Platform:** Render

The FastAPI backend is deployed using Docker.

Backend:

https://ai-interviewer-platform-wsle.onrender.com

API documentation:

https://ai-interviewer-platform-wsle.onrender.com/docs

### Database Deployment

**Database:** PostgreSQL hosted through Render.

The backend connects to the hosted database using environment-based configuration.

### Deployment Flow

```text
GitHub Repository
       |
       |
       +----------------------+
       |                      |
       v                      v
Streamlit Cloud             Render
       |                      |
       v                      v
Frontend App              FastAPI Backend
                              |
                              v
                         PostgreSQL
```

---

## ⚙️ Local Installation and Setup

Follow these instructions to run the application locally.

### Prerequisites

Install:

- Python 3.12
- Git
- Visual Studio Code
- PostgreSQL, if using a local database

### Step 1: Clone the Repository

```bash
git clone https://github.com/lokeshnangili/ai-interviewer-platform.git
```

### Step 2: Navigate to the Project

```bash
cd ai-interviewer-platform
```

### Step 3: Create a Virtual Environment

```bash
python -m venv venv
```

### Step 4: Activate the Virtual Environment

For Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 5: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 6: Configure Environment Variables

Create a `.env` file in the project root.

Add the required configuration:

```env
GROQ_API_KEY=your_groq_api_key
DATABASE_URL=your_database_connection_string
```

Use the correct database configuration for your environment.

Never upload `.env` files or API keys to GitHub.

### Step 7: Start the Backend

```bash
uvicorn backend.main:app --reload
```

Backend:

http://127.0.0.1:8000

API documentation:

http://127.0.0.1:8000/docs

### Step 8: Start the Frontend

Open another PowerShell terminal.

Activate the virtual environment:

```powershell
.\venv\Scripts\Activate.ps1
```

Run:

```bash
streamlit run frontend/app.py
```

The frontend will open in your browser.

---

## 🧪 Testing and Validation

The application was tested through a complete interview workflow.

The tested workflow included:

- Resume upload.
- Resume text extraction.
- Resume profile generation.
- Personalized question generation.
- Candidate answer submission.
- AI-based answer evaluation.
- Dynamic follow-up questions.
- Final performance report generation.
- Interview history display.

### Example Interview Results

One completed test interview produced the following results:

| Metric | Result |
|---|---|
| Job Role | Generative AI Engineer |
| Experience Level | Fresher |
| Main Questions | 3 |
| Total Answers | 8 |
| Overall Score | 8.13/10 |
| Performance | 81.3% |
| Readiness Assessment | Strong |

These are results from one test session, not a benchmark of overall model accuracy.

---

## 🔐 Security Considerations

Security is important when deploying applications that use external AI services.

This project uses environment variables to configure sensitive information.

Important practices:

- Keep API keys in environment variables or deployment secrets.
- Never commit `.env` files.
- Do not expose API keys in frontend error messages.
- Restrict access to sensitive backend operations.
- Use secure database credentials.
- Validate uploaded files.
- Add authentication and rate limiting before production use.

**Important:** Verify that any previously exposed Groq API key has been revoked and replaced. Never reuse an exposed key.

---

## ⚠️ Current Limitations

This project is a working portfolio and interview-practice application, not yet a fully production-hardened service.

Some areas require additional work:

- Persistent storage for uploaded resumes.
- Authentication and authorization.
- API rate limiting.
- More extensive error handling.
- Further validation of adaptive difficulty.
- End-to-end voice transcription testing.
- Candidate information validation.
- Improved feedback consistency.
- Automated testing and monitoring.

For production deployment, uploaded files should use durable object storage rather than relying on temporary container storage.

---

## 🔮 Future Enhancements

Potential improvements include:

- Real-time voice interviews.
- More advanced speech-to-text integration.
- Interview difficulty adaptation based on performance.
- Support for multiple technical domains.
- Coding interview challenges.
- Resume-to-job-description matching.
- Advanced analytics and candidate dashboards.
- Authentication and user profiles.
- Persistent cloud file storage.
- Interview comparison and progress tracking.

---

## 💼 Interview Explanation

### 30-Second Project Explanation

I developed an AI-powered Interviewer Platform using Python, Streamlit, FastAPI, PostgreSQL, and Generative AI.

The application allows candidates to upload their resumes and participate in personalized technical interviews. It analyzes resume information, generates relevant questions, evaluates candidate answers using a language model through Groq, and provides feedback with performance reports.

I deployed the frontend using Streamlit Community Cloud and the backend using Docker on Render, with PostgreSQL for data storage.

### 2-Minute Project Explanation

My project is an AI-powered Interviewer Platform designed to help candidates practice technical interviews.

The application starts when a candidate enters their details and uploads a resume. The backend extracts text from the resume and analyzes the candidate's skills, education, projects, and experience.

Based on this information and the selected job role, the question-generation module creates personalized interview questions using a language model accessed through the Groq API.

The candidate answers the questions through the Streamlit interface. The backend sends the answers for AI-based evaluation and receives scores, feedback, and missing technical concepts.

The platform can also generate follow-up questions based on previous answers, making the interview more interactive.

After the interview, the application generates a performance report containing the overall score, strengths, weaknesses, and improvement suggestions.

I used FastAPI for backend development, Streamlit for the frontend, PostgreSQL for storing interview data, and SQLAlchemy for database operations.

Finally, I containerized the backend using Docker and deployed it on Render. The frontend is deployed on Streamlit Community Cloud, and the source code is maintained on GitHub.

---

## 📚 Learning Resources

- [Python](https://www.python.org/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Streamlit Documentation](https://docs.streamlit.io/)
- [Groq Documentation](https://console.groq.com/docs)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [Docker Documentation](https://docs.docker.com/)
- [Render Documentation](https://render.com/docs)
- [GitHub Documentation](https://docs.github.com/)

---

## 👨‍💻 Developer

**Lokesh Nangili**

B.Tech – Artificial Intelligence and Machine Learning

- GitHub: [github.com/lokeshnangili](https://github.com/lokeshnangili)
- LinkedIn: [linkedin.com/in/lokeshnangili14](https://www.linkedin.com/in/lokeshnangili14)

---

## ⭐ Support

If you find this project interesting, consider giving the repository a star!

Thank you for visiting the AI Interviewer Platform repository.