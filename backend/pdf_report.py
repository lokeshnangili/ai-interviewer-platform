import io
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle
)
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    KeepTogether
)


def safe_text(value, default="Not available"):
    if value is None or value == "":
        return default

    if isinstance(value, (dict, list)):
        return str(value)

    return str(value)


def format_score(value):
    try:
        return f"{float(value):.1f}/10"
    except (TypeError, ValueError):
        return "Not available"


def add_page_number(canvas, document):
    canvas.saveState()

    canvas.setFont("Helvetica", 8)

    canvas.setFillColor(colors.grey)

    canvas.drawString(
        20 * mm,
        12 * mm,
        "AI Interviewer | Confidential Interview Report"
    )

    canvas.drawRightString(
        190 * mm,
        12 * mm,
        f"Page {document.page}"
    )

    canvas.restoreState()


def generate_interview_pdf(
    interview,
    candidate,
    questions,
    final_report
):
    """
    Generate a professional PDF interview report.

    Returns:
        BytesIO containing the generated PDF.
    """

    buffer = io.BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=22 * mm
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=22,
        leading=27,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#17365D"),
        spaceAfter=8
    )

    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        alignment=TA_CENTER,
        textColor=colors.grey,
        spaceAfter=18
    )

    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#17365D"),
        spaceBefore=14,
        spaceAfter=8
    )

    body_style = ParagraphStyle(
        "ReportBody",
        parent=styles["BodyText"],
        fontSize=9,
        leading=14,
        spaceAfter=6
    )

    question_style = ParagraphStyle(
        "QuestionStyle",
        parent=styles["Heading3"],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#17365D"),
        spaceBefore=10,
        spaceAfter=5
    )

    small_style = ParagraphStyle(
        "SmallStyle",
        parent=styles["BodyText"],
        fontSize=8,
        leading=11
    )

    story = []

    # ----------------------------------
    # TITLE
    # ----------------------------------

    story.append(
        Paragraph(
            "AI INTERVIEW REPORT",
            title_style
        )
    )

    story.append(
        Paragraph(
            "Candidate Performance Assessment",
            subtitle_style
        )
    )

    story.append(Spacer(1, 5))

    # ----------------------------------
    # CANDIDATE INFORMATION
    # ----------------------------------

    story.append(
        Paragraph(
            "1. Candidate Information",
            heading_style
        )
    )

    created_at = interview.created_at

    if created_at:
        created_at = created_at.strftime(
            "%d %B %Y, %I:%M %p"
        )
    else:
        created_at = "Not available"

    candidate_name = (
        candidate.name
        if candidate
        else "Unknown"
    )

    candidate_data = [
        ["Candidate Name", safe_text(candidate_name)],
        ["Job Role", safe_text(interview.job_role)],
        [
            "Experience Level",
            safe_text(interview.experience_level)
        ],
        ["Interview Date", created_at],
        ["Interview Status", safe_text(interview.status)],
    ]

    candidate_table = Table(
        candidate_data,
        colWidths=[48 * mm, 120 * mm]
    )

    candidate_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (0, -1),
             colors.HexColor("#EAF0F8")),
            ("TEXTCOLOR", (0, 0), (-1, -1),
             colors.HexColor("#222222")),
            ("FONTNAME", (0, 0), (0, -1),
             "Helvetica-Bold"),
            ("FONTNAME", (1, 0), (1, -1),
             "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.4,
             colors.HexColor("#CCCCCC")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ])
    )

    story.append(candidate_table)

    # ----------------------------------
    # OVERALL SCORE
    # ----------------------------------

    story.append(
        Paragraph(
            "2. Overall Performance",
            heading_style
        )
    )

    overall_score = (
        final_report.get("overall_score")
        if final_report
        else interview.overall_score
    )

    score_data = [
        [
            "Overall Score",
            format_score(overall_score)
        ],
        [
            "Interview Status",
            safe_text(interview.status)
        ],
        [
            "Questions Answered",
            str(
                sum(
                    1 for q in questions
                    if q.answer is not None
                )
            )
        ]
    ]

    score_table = Table(
        score_data,
        colWidths=[75 * mm, 93 * mm]
    )

    score_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1),
             colors.HexColor("#F3F6FA")),
            ("FONTNAME", (0, 0), (0, -1),
             "Helvetica-Bold"),
            ("FONTNAME", (1, 0), (1, -1),
             "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("TEXTCOLOR", (1, 0), (1, 0),
             colors.HexColor("#167D45")),
            ("GRID", (0, 0), (-1, -1), 0.4,
             colors.HexColor("#CCCCCC")),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ])
    )

    story.append(score_table)

    # ----------------------------------
    # CATEGORY SCORES
    # ----------------------------------

    story.append(
        Paragraph(
            "3. Category-wise Evaluation",
            heading_style
        )
    )

    category_scores = final_report.get(
        "category_scores",
        {}
    ) if final_report else {}

    if isinstance(category_scores, dict) and category_scores:

        category_data = [
            ["Evaluation Category", "Score"]
        ]

        for category, score in category_scores.items():

            category_data.append([
                safe_text(category),
                format_score(score)
            ])

        category_table = Table(
            category_data,
            colWidths=[110 * mm, 58 * mm],
            repeatRows=1
        )

        category_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0),
                 colors.HexColor("#17365D")),
                ("TEXTCOLOR", (0, 0), (-1, 0),
                 colors.white),
                ("FONTNAME", (0, 0), (-1, 0),
                 "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.4,
                 colors.HexColor("#CCCCCC")),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ])
        )

        story.append(category_table)

    else:

        story.append(
            Paragraph(
                "Category-wise scores are not available.",
                body_style
            )
        )

    # ----------------------------------
    # STRENGTHS
    # ----------------------------------

    story.append(
        Paragraph(
            "4. Key Strengths",
            heading_style
        )
    )

    strengths = final_report.get(
        "strengths",
        []
    ) if final_report else []

    if strengths:

        for item in strengths:

            story.append(
                Paragraph(
                    "• " + safe_text(item),
                    body_style
                )
            )

    else:

        story.append(
            Paragraph(
                "No consolidated strengths available.",
                body_style
            )
        )

    # ----------------------------------
    # WEAKNESSES
    # ----------------------------------

    story.append(
        Paragraph(
            "5. Areas for Improvement",
            heading_style
        )
    )

    weaknesses = final_report.get(
        "weaknesses",
        []
    ) if final_report else []

    if weaknesses:

        for item in weaknesses:

            story.append(
                Paragraph(
                    "• " + safe_text(item),
                    body_style
                )
            )

    else:

        story.append(
            Paragraph(
                "No consolidated improvement areas available.",
                body_style
            )
        )

    # ----------------------------------
    # RECOMMENDATIONS
    # ----------------------------------

    story.append(
        Paragraph(
            "6. Recommendations",
            heading_style
        )
    )

    recommendations = final_report.get(
        "recommendations",
        []
    ) if final_report else []

    if isinstance(recommendations, str):
        recommendations = [recommendations]

    if recommendations:

        for item in recommendations:

            story.append(
                Paragraph(
                    "• " + safe_text(item),
                    body_style
                )
            )

    else:

        story.append(
            Paragraph(
                "No additional recommendations available.",
                body_style
            )
        )

    # ----------------------------------
    # QUESTION-WISE ANALYSIS
    # ----------------------------------

    story.append(PageBreak())

    story.append(
        Paragraph(
            "7. Detailed Question Analysis",
            heading_style
        )
    )

    if not questions:

        story.append(
            Paragraph(
                "No question records are available.",
                body_style
            )
        )

    for index, question in enumerate(questions, start=1):

        answer = question.answer

        evaluation = {}

        candidate_answer = "Not answered"

        score = "Not evaluated"

        strengths = []

        improvements = []

        if answer:

            candidate_answer = safe_text(
                answer.candidate_answer
            )

            score = format_score(answer.score)

            import json

            try:
                evaluation = json.loads(
                    answer.evaluation or "{}"
                )
            except (json.JSONDecodeError, TypeError):
                evaluation = {}

            strengths = evaluation.get(
                "strengths",
                []
            )

            improvements = evaluation.get(
                "weaknesses",
                []
            )

        question_type = (
            "Follow-up Question"
            if question.is_follow_up
            else "Main Question"
        )

        question_content = [

            Paragraph(
                f"{index}. {question_type}",
                question_style
            ),

            Paragraph(
                f"<b>Question:</b> "
                f"{safe_text(question.question_text)}",
                body_style
            ),

            Paragraph(
                f"<b>Candidate Answer:</b> "
                f"{candidate_answer}",
                body_style
            ),

            Paragraph(
                f"<b>Score:</b> {score}",
                body_style
            )

        ]

        if strengths:

            question_content.append(
                Paragraph(
                    "<b>Strengths:</b> "
                    + safe_text(strengths),
                    body_style
                )
            )

        if improvements:

            question_content.append(
                Paragraph(
                    "<b>Improvements:</b> "
                    + safe_text(improvements),
                    body_style
                )
            )

        story.append(
            KeepTogether(question_content)
        )

        story.append(
            Spacer(1, 8)
        )

    # ----------------------------------
    # DIFFICULTY HISTORY
    # ----------------------------------

    difficulty_history = final_report.get(
        "difficulty_history",
        []
    ) if final_report else []

    if difficulty_history:

        story.append(
            Paragraph(
                "8. Adaptive Difficulty History",
                heading_style
            )
        )

        if isinstance(difficulty_history, list):

            for item in difficulty_history:

                story.append(
                    Paragraph(
                        "• " + safe_text(item),
                        body_style
                    )
                )

        else:

            story.append(
                Paragraph(
                    safe_text(difficulty_history),
                    body_style
                )
            )

    # ----------------------------------
    # DISCLAIMER
    # ----------------------------------

    story.append(Spacer(1, 18))

    story.append(
        Paragraph(
            "<b>Report Disclaimer:</b> This report is "
            "generated using AI-assisted evaluation. "
            "Scores and recommendations should be "
            "considered as guidance and not as the sole "
            "basis for an employment decision.",
            small_style
        )
    )

    document.build(
        story,
        onFirstPage=add_page_number,
        onLaterPages=add_page_number
    )

    buffer.seek(0)

    return buffer