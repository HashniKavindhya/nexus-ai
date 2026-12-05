"""Preview or explicitly assign legacy NexusAI records to one account."""

import argparse

from sqlalchemy import func, select, text, update

from app.database import SessionLocal
from app.models import Conversation, Document, User
from app.services.corpus import advance_corpus_revision


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--email", required=True)
    parser.add_argument("--apply", action="store_true", help="Commit ownership assignments")
    args = parser.parse_args()

    with SessionLocal.begin() as db:
        if args.apply:
            db.execute(text("SELECT pg_advisory_xact_lock(984271)"))
        user = db.scalar(select(User).where(User.email == args.email.strip().lower()))
        if user is None:
            parser.error("Register the destination account first")

        for model in (Document, Conversation):
            unowned = model.owner_id.is_(None)
            if args.apply:
                count = db.execute(update(model).where(unowned).values(owner_id=user.id)).rowcount
                if model is Document and count:
                    advance_corpus_revision(db, user.id)
            else:
                count = db.scalar(select(func.count()).select_from(model).where(unowned))
            action = "Assigned" if args.apply else "Would assign"
            print(f"{action} {count} {model.__tablename__} to user ID {user.id}")


if __name__ == "__main__":
    main()
