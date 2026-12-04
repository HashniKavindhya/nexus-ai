
from io import BytesIO

from xml.sax.saxutils import escape

from reportlab.lib import colors

from reportlab.lib.pagesizes import A4

from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle
)

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer
)


def generate_research_report(
    conversation,
    message
):

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=45,
        leftMargin=45,
        topMargin=50,
        bottomMargin=50,
        title="NexusAI Research Report"
    )

    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="NexusTitle",
            fontSize=24,
            leading=30,
            textColor=colors.HexColor(
                "#4338CA"
            ),
            spaceAfter=15
        )
    )

    styles.add(
        ParagraphStyle(
            name="SectionHeading",
            fontSize=14,
            leading=19,
            textColor=colors.HexColor(
                "#4338CA"
            ),
            spaceBefore=18,
            spaceAfter=8
        )
    )

    styles.add(
        ParagraphStyle(
            name="ResearchBody",
            fontSize=10,
            leading=16,
            spaceAfter=10
        )
    )

    story = []

    data = message.response_data or {}

    def add_text(text, style="ResearchBody"):

        safe_text = escape(str(text))

        safe_text = safe_text.replace(
            "\n",
            "<br/>"
        )

        story.append(
            Paragraph(
                safe_text,
                styles[style]
            )
        )

    def add_heading(text):

        add_text(
            text,
            "SectionHeading"
        )

    add_text(
        "NexusAI",
        "NexusTitle"
    )

    add_text(
        "Research Analysis Report",
        "Heading1"
    )

    add_text(
        conversation.title
    )

    add_text(
        f"Generated from message: {message.id}"
    )

    add_text(
        f"Created: {message.created_at}"
    )

    add_heading(
        "01 - Research Question"
    )

    add_text(
        data.get("question", "")
    )

    add_heading(
        "02 - Research Findings"
    )

    add_text(message.content)

    add_heading(
        "03 - Research Metadata"
    )

    add_text(
        f"Mode: {message.mode}"
    )

    add_text(
        f"Model: {data.get('model', 'Unknown')}"
    )

    add_text(
        f"Retrieved chunks: "
        f"{data.get('retrieved_chunks', 0)}"
    )

    add_text(
        f"Verification: "
        f"{data.get('verification_status', 'Not performed')}"
    )

    add_text(
        f"Insufficient evidence: "
        f"{data.get('insufficient_evidence', True)}"
    )

    add_heading(
        "04 - Supporting Sources"
    )

    citations = data.get(
        "citations",
        []
    )

    if not citations:

        add_text(
            "No supporting citations were recorded."
        )

    for citation in citations:

        add_text(
            f"[{citation['source_id']}] "
            f"{citation['title']} - "
            f"Page {citation['page_number']}",
            "Heading3"
        )

        add_text(
            citation["filename"]
        )

        add_text(
            citation["text"]
        )

        story.append(
            Spacer(1, 8)
        )

    activities = data.get(
        "agent_activity",
        []
    )

    if activities:

        add_heading(
            "05 - Agent Execution History"
        )

        for activity in activities:

            add_text(
                f"{activity['agent']}: "
                f"{activity['message']}"
            )

    add_heading(
        "Research Disclaimer"
    )

    add_text(
        "This report contains AI-generated findings. "
        "Citations and automated verification do not "
        "guarantee factual accuracy. Review the original "
        "documents before relying on conclusions."
    )

    def add_footer(canvas, doc):

        canvas.saveState()

        canvas.setFont(
            "Helvetica",
            9
        )

        canvas.setFillColor(
            colors.HexColor("#64748B")
        )

        canvas.drawString(
            45,
            25,
            "NexusAI | Research Intelligence"
        )

        canvas.drawRightString(
            A4[0] - 45,
            25,
            f"Page {doc.page}"
        )

        canvas.restoreState()

    document.build(
        story,
        onFirstPage=add_footer,
        onLaterPages=add_footer
    )

    return buffer.getvalue()
