import os
import streamlit as st
import streamlit.components.v1 as components
import requests
import json

# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="AI Interviewer",
    page_icon="🤖",
    layout="wide"
)

API_URL = os.getenv(
    "API_URL",
    "http://127.0.0.1:8000"
)
# ==================================================
# 2. SESSION STATE
# ==================================================

defaults = {
    "filename": None,
    "resume_analysis": None,
    "resume_original_analysis": None,
    "interview_started": False,
    "session_id": None,
    "database_interview_id": None,
    "current_question": None,
    "question_number": 0,
    "total_questions": 0,
    "current_question_is_follow_up": False,
    "current_follow_up_number": None,
    "follow_up_count": 0,
    "last_evaluation": None,
    "final_report": None,
    "candidate_name": "",
    "job_role": "Generative AI Engineer",
    "experience_level": "Fresher",
    "number_of_questions": 5,
    "voice_transcript": "",
    "voice_enabled": True,
    "selected_history_id": None,
    "last_transcribed_audio": None,
    "current_difficulty": "Medium",
    "difficulty_update": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==================================================
# 3. HELPER FUNCTIONS
# ==================================================

def api_get(endpoint):

    response = requests.get(
        f"{API_URL}{endpoint}",
        timeout=30
    )

    response.raise_for_status()

    return response.json()


def show_api_error(error):

    try:
        details = error.response.json()
        st.error(f"Backend error: {details}")

    except Exception:
        st.error(f"Something went wrong: {error}")


def display_list(items, icon="•"):

    if not items:
        st.write("No information available.")
        return

    if isinstance(items, str):
        items = [items]

    if isinstance(items, dict):
        items = [
            f"{key}: {value}"
            for key, value in items.items()
        ]

    for item in items:
        st.write(f"{icon} {item}")


def parse_json(value):

    if isinstance(value, str):

        try:
            return json.loads(value)

        except json.JSONDecodeError:
            return value

    return value


# ==================================================
# 3A. PROFESSIONAL PDF DOWNLOAD
# ==================================================

def render_pdf_download(interview_id, key_prefix="pdf"):

    if not interview_id:
        st.warning("Interview ID is unavailable.")
        return

    if st.button(
        "📄 Generate Professional PDF Report",
        key=f"{key_prefix}_generate_{interview_id}",
        type="primary"
    ):

        try:

            with st.spinner(
                "Generating your professional PDF report..."
            ):

                response = requests.get(
                    f"{API_URL}/interview-report/{interview_id}/pdf",
                    timeout=120
                )

                response.raise_for_status()

                pdf_data = response.content

                if not pdf_data.startswith(b"%PDF"):

                    st.error(
                        "The backend returned an invalid PDF file."
                    )

                    return

                st.download_button(
                    label="⬇️ Download Interview PDF",
                    data=pdf_data,
                    file_name=f"interview_report_{interview_id}.pdf",
                    mime="application/pdf",
                    key=f"{key_prefix}_download_{interview_id}"
                )

                st.success("Your PDF report is ready!")

        except requests.RequestException as error:

            show_api_error(error)

        except Exception as error:

            st.error(f"PDF generation failed: {error}")


# ==================================================
# 4. RESTORE INTERVIEW SESSION
# ==================================================

def resume_interview_session(interview_id):

    try:

        with st.spinner(
            "Restoring your previous interview..."
        ):

            response = requests.get(
                f"{API_URL}/resume-interview/{interview_id}",
                timeout=60
            )

            response.raise_for_status()

            data = response.json()

        st.session_state.session_id = data["session_id"]

        st.session_state.database_interview_id = (
            data["database_interview_id"]
        )

        st.session_state.candidate_name = data.get(
            "candidate_name", "Candidate"
        )

        st.session_state.job_role = data.get(
            "job_role", "Generative AI Engineer"
        )

        st.session_state.experience_level = data.get(
            "experience_level", "Fresher"
        )

        st.session_state.current_question = data.get(
            "question", ""
        )

        st.session_state.question_number = data.get(
            "question_number", 1
        )

        st.session_state.total_questions = data.get(
            "total_questions", 0
        )

        st.session_state.current_question_is_follow_up = (
            data.get("is_follow_up", False)
        )

        st.session_state.current_follow_up_number = (
            data.get("follow_up_number")
        )

        st.session_state.follow_up_count = data.get(
            "follow_up_count", 0
        )

        st.session_state.current_difficulty = data.get(
            "difficulty", "Medium"
        )

        st.session_state.last_evaluation = None
        st.session_state.final_report = None
        st.session_state.voice_transcript = ""
        st.session_state.last_transcribed_audio = None
        st.session_state.difficulty_update = None

        st.session_state.interview_started = True
        st.session_state.selected_history_id = None

        st.success(
            "Your previous interview has been restored successfully!"
        )

        st.rerun()

    except requests.RequestException as error:

        show_api_error(error)

    except Exception as error:

        st.error(f"Could not restore interview: {error}")


# ==================================================
# 5. DIFFICULTY DISPLAY
# ==================================================

def display_difficulty(difficulty):

    difficulty = str(difficulty or "Unknown").title()

    if difficulty == "Easy":

        st.success("🟢 Difficulty: Easy")

    elif difficulty == "Medium":

        st.warning("🟡 Difficulty: Medium")

    elif difficulty == "Hard":

        st.error("🔴 Difficulty: Hard")

    else:

        st.info(f"Difficulty: {difficulty}")


def display_difficulty_update(update):

    if not update:
        return

    update = parse_json(update)

    st.divider()

    st.subheader("🎯 Adaptive Difficulty Update")

    if isinstance(update, dict):

        previous = update.get(
            "previous_difficulty",
            update.get("old_difficulty")
        )

        new = update.get(
            "new_difficulty",
            update.get("difficulty")
        )

        reason = update.get(
            "reason",
            update.get("message", "")
        )

        if previous and new:

            if str(previous).lower() != str(new).lower():

                st.info(
                    f"Difficulty changed: **{previous} → {new}**"
                )

            else:

                st.info(
                    f"Difficulty maintained: **{new}**"
                )

        elif new:

            display_difficulty(new)

        if reason:
            st.caption(reason)

    else:

        st.info(str(update))


# ==================================================
# 6. EVALUATION DISPLAY
# ==================================================

def display_evaluation(evaluation):

    if not evaluation:

        st.info("No evaluation available.")
        return

    evaluation = parse_json(evaluation)

    if not isinstance(evaluation, dict):

        st.write(evaluation)
        return

    st.subheader("📊 Evaluation Scores")

    categories = [
        "technical_accuracy",
        "problem_solving",
        "communication",
        "relevance"
    ]

    columns = st.columns(4)

    for index, category in enumerate(categories):

        with columns[index]:

            score = evaluation.get(category, 0)

            st.metric(
                category.replace("_", " ").title(),
                f"{score}/10"
            )

    st.metric(
        "Overall Score",
        f"{evaluation.get('overall_score', 0)}/10"
    )

    st.subheader("✅ Strengths")

    display_list(
        evaluation.get("strengths", []),
        "✅"
    )

    st.subheader("⚠️ Weaknesses")

    display_list(
        evaluation.get("weaknesses", []),
        "⚠️"
    )

    st.subheader("📚 Missing Concepts")

    display_list(
        evaluation.get("missing_points", []),
        "•"
    )

    st.subheader("💡 AI Feedback")

    st.info(
        evaluation.get(
            "feedback",
            "No feedback available."
        )
    )

    with st.expander("View Improved Answer"):

        st.write(
            evaluation.get(
                "improved_answer",
                "Not available."
            )
        )


# ==================================================
# 7. AI VOICE PLAYBACK
# ==================================================

def speak_question(question):

    question_json = json.dumps(question)

    voice_html = f"""
    <!DOCTYPE html>
    <html>
    <body>

    <button onclick="speakQuestion()"
        style="background-color:#2563eb;color:white;
        padding:12px 22px;border:none;border-radius:8px;
        font-size:16px;cursor:pointer;">
        🔊 Speak Interview Question
    </button>

    <button onclick="stopSpeech()"
        style="background-color:#dc2626;color:white;
        padding:12px 22px;border:none;border-radius:8px;
        font-size:16px;cursor:pointer;margin-left:8px;">
        ⏹ Stop
    </button>

    <script>

        const question = {question_json};

        function speakQuestion() {{
            window.speechSynthesis.cancel();

            const utterance = new SpeechSynthesisUtterance(question);

            utterance.lang = "en-IN";
            utterance.rate = 0.95;
            utterance.pitch = 1;

            window.speechSynthesis.speak(utterance);
        }}

        function stopSpeech() {{
            window.speechSynthesis.cancel();
        }}

    </script>

    </body>
    </html>
    """

    components.html(
        voice_html,
        height=65
    )


# ==================================================
# 8. SPEECH TO TEXT
# ==================================================

def transcribe_audio(audio_file):

    try:

        with st.spinner(
            "🎧 AI is listening to your answer..."
        ):

            response = requests.post(
                f"{API_URL}/transcribe-audio",
                files={
                    "file": (
                        "answer.wav",
                        audio_file.getvalue(),
                        "audio/wav"
                    )
                },
                timeout=180
            )

            response.raise_for_status()

            data = response.json()

            transcript = data.get(
                "transcription",
                data.get("transcript", "")
            ).strip()

            if not transcript:

                st.warning(
                    "No speech detected. Please try again."
                )

                return

            st.session_state.voice_transcript = transcript

            st.session_state.last_transcribed_audio = (
                audio_file.getvalue()
            )

            st.success(
                "Speech converted into text successfully!"
            )

    except requests.RequestException as error:

        show_api_error(error)


# ==================================================
# 9. HISTORICAL INTERVIEW DISPLAY
# ==================================================

def display_historical_interview(interview_id):

    try:

        details = api_get(
            f"/interview-history/{interview_id}"
        )

        st.subheader("📋 Candidate Information")

        candidate = details.get("candidate", {})

        col1, col2, col3 = st.columns(3)

        with col1:

            st.metric(
                "Candidate",
                candidate.get("name", "Unknown")
            )

        with col2:

            st.metric(
                "Job Role",
                details.get("job_role", "Unknown")
            )

        with col3:

            st.metric(
                "Status",
                details.get("status", "Unknown").title()
            )

        score = details.get("overall_score")

        st.metric(
            "Overall Interview Score",
            f"{score}/10" if score is not None else "Not completed"
        )

        final_report = parse_json(
            details.get("final_report")
        )

        if isinstance(final_report, dict) and final_report:

            st.divider()

            st.subheader("🏆 Final Performance Report")

            col1, col2, col3 = st.columns(3)

            with col1:

                st.metric(
                    "Overall Score",
                    f"{final_report.get('overall_score', 0)}/10"
                )

            with col2:

                st.metric(
                    "Readiness",
                    final_report.get("readiness", "N/A")
                )

            with col3:

                st.metric(
                    "Main Questions Answered",
                    final_report.get("questions_answered", 0)
                )

            st.caption(
                "Total answers including follow-ups: "
                f"{final_report.get('total_answers_including_follow_ups', 0)}"
            )

            difficulty_history = final_report.get(
                "difficulty_history", []
            )

            if difficulty_history:

                st.divider()

                st.subheader("🎯 Adaptive Difficulty History")

                for index, item in enumerate(
                    difficulty_history, 1
                ):

                    if isinstance(item, dict):

                        question_number = item.get(
                            "question_number", index
                        )

                        difficulty = item.get(
                            "difficulty",
                            item.get("level", "Unknown")
                        )

                        st.write(
                            f"Question {question_number}: **{difficulty}**"
                        )

                    else:

                        st.write(
                            f"Question {index}: **{item}**"
                        )

            category_scores = final_report.get(
                "category_scores", {}
            )

            if category_scores:

                st.subheader("Performance Breakdown")

                st.bar_chart(category_scores)

            st.subheader("💪 Overall Strengths")

            display_list(
                final_report.get("strengths", []),
                "✅"
            )

            st.subheader("📈 Areas to Improve")

            display_list(
                final_report.get("weaknesses", []),
                "⚠️"
            )

            st.subheader("🎯 Recommendations")

            for recommendation in final_report.get(
                "recommendations", []
            ):

                if isinstance(recommendation, dict):

                    with st.expander(
                        recommendation.get(
                            "area",
                            "Recommendation"
                        )
                    ):

                        st.write(
                            recommendation.get(
                                "recommendation",
                                ""
                            )
                        )

                else:

                    st.write(recommendation)

            st.download_button(
                label="📥 Download Final Report",
                data=json.dumps(
                    final_report,
                    indent=4,
                    ensure_ascii=False
                ),
                file_name=f"interview_{interview_id}_report.json",
                mime="application/json",
                key=f"download_report_{interview_id}"
            )

        elif details.get("status") != "completed":

            st.info(
                "This interview is still in progress. "
                "The final report will appear after completion."
            )

        # PROFESSIONAL PDF DOWNLOAD

        if details.get("status") == "completed":

            st.divider()

            st.subheader("📄 Professional Interview Report")

            render_pdf_download(
                interview_id,
                key_prefix="history_pdf"
            )

        st.divider()

        st.subheader("📝 Questions and Answers")

        question_records = details.get("questions", [])

        if not question_records:

            st.info(
                "No question-and-answer records are available."
            )

        for question in question_records:

            is_follow_up = question.get(
                "is_follow_up", False
            )

            if is_follow_up:

                main_number = question.get(
                    "main_question_number", "?"
                )

                follow_up_number = question.get(
                    "follow_up_number", "?"
                )

                title = (
                    f"Follow-up {follow_up_number} "
                    f"for Question {main_number}"
                )

            else:

                title = (
                    f"Question {question.get('question_number', '?')}"
                )

            with st.expander(title):

                if is_follow_up:

                    st.info(
                        "🔄 Dynamic AI follow-up question"
                    )

                else:

                    display_difficulty(
                        question.get("difficulty", "Unknown")
                    )

                st.markdown("**Interview Question**")

                st.write(
                    question.get("question", "")
                )

                candidate_answer = question.get(
                    "candidate_answer"
                )

                if candidate_answer:

                    st.markdown("**Candidate's Answer**")

                    st.write(candidate_answer)

                    st.divider()

                    st.markdown("**Answer Evaluation**")

                    evaluation = parse_json(
                        question.get("evaluation")
                    )

                    display_evaluation(evaluation)

                    improvements = question.get(
                        "improvements", []
                    )

                    if improvements:

                        st.subheader(
                            "📌 Additional Improvements"
                        )

                        display_list(
                            improvements,
                            "⚠️"
                        )

                else:

                    st.warning(
                        "This question has not been answered yet."
                    )

    except requests.RequestException as error:

        show_api_error(error)


# ==================================================
# 10. HEADER
# ==================================================

st.title("🤖 AI Interviewer")

st.subheader(
    "Your Personal AI-Powered Technical Interview Platform"
)

st.write(
    """
    Prepare for your dream job with an AI-powered interview.

    Upload your resume, select your target role, answer personalized
    interview questions, and receive an AI-generated performance report.

    You can answer questions using your microphone.

    The AI interviewer can ask dynamic follow-up questions
    based on your actual answers.

    Interview difficulty automatically adapts based on your performance.
    """
)

st.divider()


# ==================================================
# 11. INTERVIEW HISTORY DASHBOARD
# ==================================================

st.header("📚 Interview History")

st.write(
    "View previous interviews, answers and AI performance reports. "
    "You can also resume unfinished interviews."
)

if st.button("🔄 Refresh Interview History"):

    st.rerun()

try:

    history_data = api_get("/interview-history")

    interviews = history_data.get("interviews", [])

    if interviews:

        st.success(
            f"Found {len(interviews)} previous interview(s)."
        )

        completed_count = sum(
            1 for item in interviews
            if item.get("status") == "completed"
        )

        in_progress_count = sum(
            1 for item in interviews
            if item.get("status") == "in_progress"
        )

        col1, col2, col3 = st.columns(3)

        with col1:

            st.metric(
                "Total Interviews",
                len(interviews)
            )

        with col2:

            st.metric(
                "Completed",
                completed_count
            )

        with col3:

            st.metric(
                "In Progress",
                in_progress_count
            )

        for interview in interviews:

            interview_id = interview.get("interview_id")

            job_title = interview.get(
                "job_role",
                "Unknown Role"
            )

            candidate = interview.get(
                "candidate_name",
                "Candidate"
            )

            status = interview.get(
                "status",
                "Unknown"
            )

            with st.expander(
                f"Interview #{interview_id} — {job_title} — {candidate}"
            ):

                col1, col2, col3 = st.columns(3)

                with col1:

                    st.write("**Candidate**")
                    st.write(candidate)

                with col2:

                    st.write("**Experience**")

                    st.write(
                        interview.get(
                            "experience_level",
                            "Unknown"
                        )
                    )

                with col3:

                    st.write("**Status**")
                    st.write(status.title())

                score = interview.get("overall_score")

                st.metric(
                    "Overall Score",
                    f"{score}/10" if score is not None else "Not completed"
                )

                if status == "in_progress":

                    st.info(
                        "This interview is unfinished. "
                        "Your saved progress is available."
                    )

                    if st.button(
                        "▶️ Resume Interview",
                        key=f"resume_{interview_id}",
                        type="primary"
                    ):

                        resume_interview_session(
                            interview_id
                        )

                if st.button(
                    "📊 View Full Interview Report",
                    key=f"view_{interview_id}"
                ):

                    st.session_state.selected_history_id = (
                        interview_id
                    )

                if st.session_state.get(
                    "selected_history_id"
                ) == interview_id:

                    st.divider()

                    display_historical_interview(
                        interview_id
                    )

    else:

        st.info("No previous interviews found.")

except requests.RequestException as error:

    st.error(
        f"Unable to load interview history: {error}"
    )

st.divider()


# ==================================================
# 12. CANDIDATE INFORMATION
# ==================================================

st.header("👤 Candidate Information")

col1, col2 = st.columns(2)

with col1:

    candidate_name = st.text_input(
        "Your Name",
        value=st.session_state.candidate_name,
        placeholder="Enter your full name"
    )

with col2:

    roles = [
        "Generative AI Engineer",
        "AI Engineer",
        "Machine Learning Engineer",
        "Python Developer",
        "Data Scientist",
        "NLP Engineer",
        "Data Analyst",
        "Software Developer"
    ]

    role_index = (
        roles.index(st.session_state.job_role)
        if st.session_state.job_role in roles
        else 0
    )

    job_role = st.selectbox(
        "Select Job Role",
        roles,
        index=role_index
    )

col3, col4 = st.columns(2)

with col3:

    experience_options = [
        "Fresher",
        "Junior",
        "Experienced"
    ]

    experience_index = (
        experience_options.index(
            st.session_state.experience_level
        )
        if st.session_state.experience_level in experience_options
        else 0
    )

    experience_level = st.selectbox(
        "Experience Level",
        experience_options,
        index=experience_index
    )

with col4:

    question_options = [3, 5, 8, 10]

    question_index = (
        question_options.index(
            st.session_state.number_of_questions
        )
        if st.session_state.number_of_questions in question_options
        else 1
    )

    number_of_questions = st.selectbox(
        "Number of Interview Questions",
        question_options,
        index=question_index
    )

if not st.session_state.interview_started:

    st.session_state.candidate_name = candidate_name

    st.session_state.job_role = job_role

    st.session_state.experience_level = experience_level

    st.session_state.number_of_questions = number_of_questions

st.divider()


# ==================================================
# 13. RESUME UPLOAD
# ==================================================

st.header("📄 Upload Your Resume")

uploaded_file = st.file_uploader(
    "Upload your resume in PDF format",
    type=["pdf"]
)

if st.button(
    "Upload and Analyze Resume",
    type="primary"
):

    if not candidate_name.strip():

        st.warning("Please enter your name.")

    elif uploaded_file is None:

        st.warning("Please upload your resume.")

    else:

        try:

            with st.spinner(
                "Uploading and analyzing your resume..."
            ):

                files = {
                    "file": (
                        uploaded_file.name,
                        uploaded_file.getvalue(),
                        "application/pdf"
                    )
                }

                upload_response = requests.post(
                    f"{API_URL}/upload-resume",
                    files=files,
                    timeout=120
                )

                upload_response.raise_for_status()

                upload_data = upload_response.json()

                st.session_state.filename = (
                    upload_data["filename"]
                )

                analysis_response = requests.post(
                    f"{API_URL}/analyze-resume",
                    json={
                        "filename": st.session_state.filename
                    },
                    timeout=120
                )

                analysis_response.raise_for_status()

                analysis_data = analysis_response.json()

                st.session_state.resume_analysis = (
                    analysis_data["analysis"]
                )

                st.session_state.resume_original_analysis = (
                    analysis_data.get(
                        "original_analysis",
                        analysis_data["analysis"]
                    )
                )

                st.session_state.interview_started = False

                st.session_state.session_id = None

                st.session_state.database_interview_id = None

                st.session_state.current_question = None

                st.session_state.question_number = 0

                st.session_state.total_questions = 0

                st.session_state.current_question_is_follow_up = False

                st.session_state.current_follow_up_number = None

                st.session_state.follow_up_count = 0

                st.session_state.last_evaluation = None

                st.session_state.final_report = None

                st.session_state.voice_transcript = ""

                st.session_state.last_transcribed_audio = None

                st.session_state.current_difficulty = "Medium"

                st.session_state.difficulty_update = None

                # Clear old editor state when a different resume is uploaded.
                old_editor_key = (
                    f"resume_profile_editor_{st.session_state.filename}"
                )

                if old_editor_key in st.session_state:
                    del st.session_state[old_editor_key]

            st.success(
                "Resume uploaded and analyzed successfully!"
            )

            st.rerun()

        except requests.RequestException as error:

            show_api_error(error)

        except Exception as error:

            st.error(
                f"Something went wrong: {error}"
            )


# ==================================================
# 14. RESUME ANALYSIS AND PROFILE EDITOR
# ==================================================

if st.session_state.resume_analysis is not None:

    st.divider()

    st.header("📊 Resume Analysis")

    analysis = st.session_state.resume_analysis

    st.success(
        "Your resume has been analyzed successfully."
    )

    # ----------------------------------------------
    # ORIGINAL AI ANALYSIS
    # ----------------------------------------------

    with st.expander(
        "🤖 View Original AI Resume Analysis"
    ):

        original_analysis = (
            st.session_state.resume_original_analysis
        )

        if original_analysis is not None:

            st.json(original_analysis)

        else:

            st.info(
                "Original analysis is unavailable."
            )

    # ----------------------------------------------
    # EDITABLE RESUME PROFILE
    # ----------------------------------------------

    st.divider()

    st.subheader("✏️ Edit Your Resume Profile")

    st.write(
        """
        Review the information extracted from your resume.

        You can edit your candidate information, professional summary,
        education, technical skills, work experience, projects,
        certifications, languages and other details.

        Your changes will be saved in the database and used
        to generate personalized interview questions.
        """
    )

    if isinstance(analysis, dict):

        editor_key = (
            f"resume_profile_editor_{st.session_state.filename}"
        )

        # Initialize editor only once for each uploaded resume.
        if editor_key not in st.session_state:

            st.session_state[editor_key] = json.dumps(
                analysis,
                indent=4,
                ensure_ascii=False
            )

        edited_profile_json = st.text_area(
            "Resume Profile (Editable JSON)",
            key=editor_key,
            height=550,
            help=(
                "Edit your resume information while maintaining "
                "valid JSON format."
            )
        )

        col1, col2 = st.columns(2)

        # ------------------------------------------
        # SAVE PROFILE
        # ------------------------------------------

        with col1:

            if st.button(
                "💾 Save Resume Profile",
                type="primary",
                key="save_resume_profile"
            ):

                try:

                    edited_profile = json.loads(
                        edited_profile_json
                    )

                    if not isinstance(edited_profile, dict):

                        st.error(
                            "The resume profile must be a JSON object."
                        )

                    elif not edited_profile:

                        st.error(
                            "The resume profile cannot be empty."
                        )

                    else:

                        with st.spinner(
                            "Saving your edited resume profile..."
                        ):

                            response = requests.put(
                                f"{API_URL}/resume-profile/"
                                f"{st.session_state.filename}",
                                json={
                                    "profile": edited_profile
                                },
                                timeout=60
                            )

                            response.raise_for_status()

                            saved_data = response.json()

                        saved_profile = saved_data.get(
                            "profile",
                            edited_profile
                        )

                        st.session_state.resume_analysis = (
                            saved_profile
                        )

                        st.success(
                            "Your resume profile has been saved successfully!"
                        )

                        st.info(
                            "Your edited profile will be used "
                            "when generating interview questions."
                        )

                except json.JSONDecodeError as error:

                    st.error(
                        f"Invalid JSON format. Please correct it: {error}"
                    )

                except requests.RequestException as error:

                    show_api_error(error)

                except Exception as error:

                    st.error(
                        f"Could not save resume profile: {error}"
                    )

        # ------------------------------------------
        # RESET TO ORIGINAL PROFILE
        # ------------------------------------------

        with col2:

            if st.button(
                "🔄 Reset to Original AI Analysis",
                key="reset_resume_profile"
            ):

                original_profile = (
                    st.session_state.resume_original_analysis
                )

                if isinstance(original_profile, dict):

                    try:

                        with st.spinner(
                            "Restoring original resume profile..."
                        ):

                            response = requests.put(
                                f"{API_URL}/resume-profile/"
                                f"{st.session_state.filename}",
                                json={
                                    "profile": original_profile
                                },
                                timeout=60
                            )

                            response.raise_for_status()

                            saved_data = response.json()

                        restored_profile = saved_data.get(
                            "profile",
                            original_profile
                        )

                        st.session_state.resume_analysis = (
                            restored_profile
                        )

                        if editor_key in st.session_state:

                            del st.session_state[editor_key]

                        st.success(
                            "Original AI-extracted profile restored."
                        )

                        st.rerun()

                    except requests.RequestException as error:

                        show_api_error(error)

                else:

                    st.warning(
                        "Original resume analysis is unavailable."
                    )

    else:

        st.json(analysis)


# ==================================================
# 15. START INTERVIEW
# ==================================================

if st.session_state.filename:

    st.divider()

    st.header("🎯 Start Your AI Interview")

    st.write(
        f"Candidate: **{st.session_state.candidate_name}**"
    )

    st.write(
        f"Target Role: **{st.session_state.job_role}**"
    )

    st.write(
        f"Experience Level: **{st.session_state.experience_level}**"
    )

    if (
        not st.session_state.interview_started
        and not st.session_state.final_report
    ):

        if st.button(
            "🚀 Start AI Interview",
            type="primary"
        ):

            try:

                with st.spinner(
                    "AI is generating personalized questions..."
                ):

                    response = requests.post(
                        f"{API_URL}/start-interview",
                        json={
                            "filename": st.session_state.filename,
                            "candidate_name": st.session_state.candidate_name,
                            "job_role": st.session_state.job_role,
                            "experience_level": st.session_state.experience_level,
                            "number_of_questions": st.session_state.number_of_questions
                        },
                        timeout=180
                    )

                    response.raise_for_status()

                    data = response.json()

                    st.session_state.session_id = (
                        data["session_id"]
                    )

                    st.session_state.database_interview_id = (
                        data.get("database_interview_id")
                    )

                    st.session_state.current_question = (
                        data["question"]
                    )

                    st.session_state.question_number = (
                        data["current_question_number"]
                    )

                    st.session_state.total_questions = (
                        data["total_questions"]
                    )

                    st.session_state.current_question_is_follow_up = (
                        data.get("is_follow_up", False)
                    )

                    st.session_state.current_follow_up_number = (
                        data.get("follow_up_number")
                    )

                    st.session_state.follow_up_count = 0

                    st.session_state.interview_started = True

                    st.session_state.last_evaluation = None

                    st.session_state.final_report = None

                    st.session_state.voice_transcript = ""

                    st.session_state.difficulty_update = None

                    st.session_state.current_difficulty = data.get(
                        "difficulty",
                        "Medium"
                    )

                st.success(
                    "Your AI interview has started!"
                )

                st.rerun()

            except requests.RequestException as error:

                show_api_error(error)

            except Exception as error:

                st.error(
                    f"Something went wrong: {error}"
                )


# ==================================================
# 16. LIVE VOICE INTERVIEW
# ==================================================

if st.session_state.interview_started:

    st.divider()

    st.header("🎙️ Live AI Voice Interview")

    current_number = st.session_state.question_number

    total_number = st.session_state.total_questions

    progress = (
        min(current_number / total_number, 1.0)
        if total_number > 0 else 0.0
    )

    st.progress(progress)

    st.caption(
        f"Main Question {current_number} of {total_number}"
    )

    if st.session_state.current_question_is_follow_up:

        follow_up_number = (
            st.session_state.current_follow_up_number
        )

        st.warning(
            f"🔄 Dynamic Follow-up {follow_up_number} of 2 "
            f"for Main Question {current_number}"
        )

        st.caption(
            "The AI generated this question based on your previous answer."
        )

    else:

        st.success(
            f"📝 Main Interview Question {current_number}"
        )

    st.subheader("🎯 Current Interview Difficulty")

    display_difficulty(
        st.session_state.current_difficulty
    )

    if st.session_state.current_question_is_follow_up:

        st.caption(
            "This follow-up belongs to the current main question. "
            "Its difficulty does not independently change the adaptive level."
        )

    current_question = st.session_state.current_question

    st.subheader("🤖 AI Interviewer")

    st.info(current_question)

    st.markdown(
        "### 🔊 Listen to the Interview Question"
    )

    st.caption(
        "Click the button below to hear the AI interviewer speak."
    )

    st.session_state.voice_enabled = st.toggle(
        "Enable AI voice playback",
        value=st.session_state.voice_enabled
    )

    if st.session_state.voice_enabled:

        speak_question(current_question)

    else:

        st.info("Voice playback is disabled.")

    st.divider()

    st.subheader("🎤 Record Your Answer")

    st.write(
        "Use your microphone to answer the interview question."
    )

    audio_file = st.audio_input(
        "Record your interview answer"
    )

    if audio_file is not None:

        st.audio(audio_file)

        if st.button(
            "🧠 Convert Speech to Text",
            type="secondary"
        ):

            transcribe_audio(audio_file)

            st.rerun()

    st.divider()

    st.subheader("📝 Your Answer")

    st.caption(
        "You can type your answer or record it using the microphone. "
        "Review the transcription before submitting."
    )

    with st.form("answer_form"):

        candidate_answer = st.text_area(
            "Write or edit your answer",
            value=st.session_state.voice_transcript,
            height=200,
            placeholder="Your answer will appear here after transcription..."
        )

        submitted = st.form_submit_button(
            "🚀 Submit Answer",
            type="primary"
        )

    if submitted:

        if not candidate_answer.strip():

            st.warning(
                "Please enter or record your answer."
            )

        else:

            try:

                with st.spinner(
                    "🤖 AI is evaluating your answer..."
                ):

                    response = requests.post(
                        f"{API_URL}/submit-answer",
                        json={
                            "session_id": st.session_state.session_id,
                            "candidate_answer": candidate_answer
                        },
                        timeout=180
                    )

                    response.raise_for_status()

                    data = response.json()

                    st.session_state.last_evaluation = (
                        data.get("evaluation")
                    )

                    st.session_state.voice_transcript = ""

                    st.session_state.last_transcribed_audio = None

                    if data["status"] == "completed":

                        st.session_state.final_report = (
                            data["final_report"]
                        )

                        st.session_state.interview_started = False

                        st.session_state.difficulty_update = None

                    else:

                        was_follow_up = (
                            st.session_state.current_question_is_follow_up
                        )

                        next_is_follow_up = data.get(
                            "is_follow_up",
                            False
                        )

                        st.session_state.current_question = (
                            data["next_question"]
                        )

                        st.session_state.question_number = data.get(
                            "current_question_number",
                            st.session_state.question_number
                        )

                        st.session_state.current_question_is_follow_up = (
                            next_is_follow_up
                        )

                        st.session_state.current_follow_up_number = (
                            data.get("follow_up_number")
                        )

                        st.session_state.follow_up_count = data.get(
                            "follow_up_count",
                            0
                        )

                        if not next_is_follow_up:

                            st.session_state.current_difficulty = data.get(
                                "difficulty",
                                st.session_state.current_difficulty
                            )

                        elif was_follow_up:

                            pass

                        st.session_state.difficulty_update = data.get(
                            "difficulty_update"
                        )

                st.success(
                    "Answer submitted successfully!"
                )

                st.rerun()

            except requests.RequestException as error:

                show_api_error(error)

            except Exception as error:

                st.error(
                    f"Something went wrong: {error}"
                )


# ==================================================
# 17. ANSWER EVALUATION
# ==================================================

if st.session_state.last_evaluation:

    st.divider()

    st.header("📊 Latest Answer Evaluation")

    display_evaluation(
        st.session_state.last_evaluation
    )

    if st.session_state.difficulty_update:

        display_difficulty_update(
            st.session_state.difficulty_update
        )


# ==================================================
# 18. FINAL INTERVIEW REPORT
# ==================================================

if st.session_state.final_report:

    report = st.session_state.final_report

    st.divider()

    st.header("🏆 Final Interview Performance Report")

    st.success(
        "Congratulations! You completed your AI interview."
    )

    st.subheader(
        f"Candidate: {st.session_state.candidate_name}"
    )

    st.write(
        f"Job Role: {report.get('job_role', 'N/A')}"
    )

    st.write(
        f"Experience: {report.get('experience_level', 'N/A')}"
    )

    col1, col2, col3 = st.columns(3)

    with col1:

        st.metric(
            "Overall Score",
            f"{report.get('overall_score', 0)}/10"
        )

    with col2:

        st.metric(
            "Performance",
            f"{report.get('overall_score', 0) * 10:.1f}%"
        )

    with col3:

        st.metric(
            "Interview Readiness",
            report.get("readiness", "N/A")
        )

    st.caption(
        f"Main questions: {report.get('questions_answered', 0)} / "
        f"{report.get('total_questions', 0)} | "
        f"Total answers including follow-ups: "
        f"{report.get('total_answers_including_follow_ups', 0)}"
    )

    st.divider()

    st.subheader("🎯 Adaptive Difficulty Journey")

    difficulty_history = report.get(
        "difficulty_history", []
    )

    if difficulty_history:

        for index, item in enumerate(
            difficulty_history, 1
        ):

            if isinstance(item, dict):

                question_number = item.get(
                    "question_number",
                    index
                )

                difficulty = item.get(
                    "difficulty",
                    item.get("level", "Unknown")
                )

            else:

                question_number = index

                difficulty = str(item)

            st.write(
                f"**Question {question_number}:** {difficulty}"
            )

    else:

        st.info(
            "Difficulty history is not available for this interview."
        )

    st.divider()

    st.subheader("📊 Performance Analysis")

    category_scores = report.get(
        "category_scores", {}
    )

    if category_scores:

        st.bar_chart(category_scores)

    st.subheader("💪 Strengths")

    display_list(
        report.get("strengths", []),
        "✅"
    )

    st.subheader("📈 Areas to Improve")

    display_list(
        report.get("weaknesses", []),
        "⚠️"
    )

    st.subheader("📚 Missing Technical Concepts")

    display_list(
        report.get("missing_points", []),
        "•"
    )

    st.divider()

    st.subheader(
        "🎯 Personalized Learning Recommendations"
    )

    for recommendation in report.get(
        "recommendations", []
    ):

        if isinstance(recommendation, dict):

            with st.expander(
                recommendation.get(
                    "area",
                    "Recommendation"
                )
            ):

                st.write(
                    recommendation.get(
                        "recommendation",
                        ""
                    )
                )

        else:

            st.write(recommendation)

    st.divider()

    st.subheader("📝 Question-by-Question Analysis")

    for item in report.get(
        "question_analysis", []
    ):

        is_follow_up = item.get(
            "is_follow_up",
            False
        )

        if is_follow_up:

            title = (
                f"Follow-up {item.get('follow_up_number', '?')} "
                f"for Question {item.get('main_question_number', '?')}"
            )

        else:

            title = (
                f"Question {item.get('main_question_number', '?')}"
            )

        with st.expander(
            f"{title} — Score: {item.get('overall_score', 0)}/10"
        ):

            if not is_follow_up:

                display_difficulty(
                    item.get("difficulty", "Unknown")
                )

            st.write("**Question:**")

            st.write(
                item.get("question", "")
            )

            st.write("**Your Answer:**")

            st.write(
                item.get("candidate_answer", "")
            )

            st.write("**Evaluation:**")

            display_evaluation(
                item.get("evaluation", {})
            )

    report_json = json.dumps(
        report,
        indent=4,
        ensure_ascii=False
    )

    st.download_button(
        label="📥 Download Complete Interview Report",
        data=report_json,
        file_name="interview_report.json",
        mime="application/json",
        key="download_final_report_json"
    )

    # PROFESSIONAL PDF DOWNLOAD

    st.divider()

    st.subheader("📄 Professional PDF Interview Report")

    render_pdf_download(
        st.session_state.database_interview_id,
        key_prefix="final_pdf"
    )

    st.divider()

    if st.button("🔄 Start a New Interview"):

        for key, value in defaults.items():

            st.session_state[key] = value

        st.rerun()


# ==================================================
# 19. FOOTER
# ==================================================

st.divider()

st.caption(
    "AI Interviewer | Built using Python, FastAPI, Streamlit, "
    "Groq LLM and Whisper Speech Recognition."
)
