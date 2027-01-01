\# AI Interviewer Platform



An AI-powered interview platform that analyzes candidate resumes, generates personalized technical interview questions, conducts interactive interviews, evaluates candidate responses, and generates professional interview reports.



\## Project Overview



The AI Interviewer Platform automates important stages of the technical interview process using Generative AI, NLP, and backend technologies.



Candidates can upload their resumes, select their target job role, participate in AI-driven interviews, receive answer evaluations, and review their interview performance.



\## Key Features



\- \*\*Resume Analysis:\*\* Extracts and analyzes information from uploaded PDF resumes.

\- \*\*AI Question Generation:\*\* Generates personalized interview questions based on candidate profiles and job roles.

\- \*\*Dynamic Follow-up Questions:\*\* Generates follow-up questions based on candidate responses.

\- \*\*Adaptive Difficulty:\*\* Adjusts interview difficulty according to candidate performance.

\- \*\*Answer Evaluation:\*\* Evaluates responses and provides scores, strengths, and improvement suggestions.

\- \*\*Interactive Interviews:\*\* Supports text-based answers and voice input.

\- \*\*AI Voice Interaction:\*\* Supports spoken interview questions and responses.

\- \*\*Interview History:\*\* Stores and retrieves previous interview sessions.

\- \*\*Session Recovery:\*\* Supports recovery of saved interview sessions.

\- \*\*Resume Profile Editing:\*\* Allows candidates to review and edit extracted resume information.

\- \*\*PDF Reports:\*\* Generates professional interview performance reports.



\## Technology Stack



\### Frontend

\- Python

\- Streamlit



\### Backend

\- Python

\- FastAPI

\- Uvicorn



\### Generative AI

\- Groq API

\- OpenAI-compatible API

\- Large Language Models



\### Database

\- PostgreSQL

\- SQLite

\- SQLAlchemy



\### AI / NLP / Document Processing

\- PyMuPDF

\- Python NLP processing

\- AI-based response evaluation



\### Deployment

\- Docker

\- Render

\- Streamlit Community Cloud



\## Project Architecture



```text

AI Interviewer Platform

│

├── frontend/

│   └── app.py

│

├── backend/

│   ├── main.py

│   ├── resume\_parser.py

│   ├── resume\_analyzer.py

│   ├── question\_generator.py

│   ├── interview\_engine.py

│   ├── evaluator.py

│   └── pdf\_report.py

│

├── database/

│   └── database.py

│

├── uploads/

│

├── requirements.txt

├── Dockerfile

├── .dockerignore

├── .gitignore

└── README.md

```



\## Application Workflow



1\. Candidate uploads a resume.

2\. Backend extracts text from the PDF.

3\. AI analyzes the candidate's skills and experience.

4\. Candidate selects a job role and experience level.

5\. AI generates personalized interview questions.

6\. Candidate answers questions through text or voice.

7\. AI evaluates answers and generates feedback.

8\. Follow-up questions and difficulty adjustments support an adaptive interview.

9\. Interview information is stored in the database.

10\. Candidate can review interview history and download a PDF report.



\## Installation and Setup



\### 1. Clone the Repository



```bash

git clone YOUR\_GITHUB\_REPOSITORY\_URL

cd ai\_interviewer

```



\### 2. Create a Virtual Environment



```bash

python -m venv venv

```



Activate it on Windows:



```powershell

venv\\Scripts\\activate

```



\### 3. Install Dependencies



```bash

pip install -r requirements.txt

```



\### 4. Configure Environment Variables



Create a `.env` file in the project root.



```env

GROQ\_API\_KEY=your\_groq\_api\_key

DATABASE\_URL=sqlite:///./ai\_interviewer.db

```



For PostgreSQL deployment, configure the appropriate PostgreSQL connection URL through your hosting provider's environment variables.



Never upload your `.env` file to GitHub.



\### 5. Start the Backend



```bash

uvicorn backend.main:app --reload

```



Backend API:



```text

http://127.0.0.1:8000

```



API documentation:



```text

http://127.0.0.1:8000/docs

```



\### 6. Start the Frontend



Open another terminal:



```bash

streamlit run frontend/app.py

```



\## Database



The application uses SQLAlchemy ORM and supports SQLite for local development and PostgreSQL for cloud deployment.



Database tables:



\- Candidates

\- Resume Profiles

\- Interviews

\- Interview Sessions

\- Interview Questions

\- Interview Answers



\## Future Improvements



\- Candidate authentication and authorization.

\- Advanced interview analytics.

\- More specialized technical interview categories.

\- Improved speech recognition and voice interaction.

\- Secure cloud storage for uploaded resumes.

\- Interview comparison and performance tracking.



\## Author



\*\*Lokesh Nangili\*\*



AI \& ML Graduate | Generative AI | Machine Learning | Python



LinkedIn: https://www.linkedin.com/in/lokeshnangili14



GitHub: https://github.com/lokeshnangili


