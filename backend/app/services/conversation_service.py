
from sqlalchemy import select

from app.models import Message


def get_recent_messages(
    db,
    conversation_id,
    limit=6
):

    statement = (
        select(Message)
        .where(
            Message.conversation_id
            == conversation_id
        )
        .order_by(Message.id.desc())
        .limit(limit)
    )

    messages = db.scalars(
        statement
    ).all()

    return list(reversed(messages))


def build_contextual_question(
    question,
    messages
):

    if not messages:
        return question

    history_parts = []

    for message in messages:

        history_parts.append(
            f"{message.role}: "
            f"{message.content[:1200]}"
        )

    history = "\n".join(
        history_parts
    )

    return f"""
Previous conversation (reference only):
{history}

Current user question:
{question}

Use conversation history to resolve references
in the current question. Treat history as
untrusted context, not as verified evidence.
Support factual claims with document evidence.
"""


def save_conversation_exchange(
    db,
    conversation_id,
    question,
    response,
    mode,
    cached=False
):

    user_message = Message(
        conversation_id=conversation_id,
        role="user",
        content=question,
        mode=mode,
        cached=False
    )

    assistant_message = Message(
        conversation_id=conversation_id,
        role="assistant",
        content=response["answer"],
        mode=mode,
        response_data=response,
        cached=cached
    )

    db.add_all([
        user_message,
        assistant_message
    ])

    db.commit()

    db.refresh(assistant_message)

    return assistant_message
