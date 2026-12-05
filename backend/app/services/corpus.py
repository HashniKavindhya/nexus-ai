from sqlalchemy import update

from app.models import User


def advance_corpus_revision(db, owner_id):
    """Invalidate this owner's cached evidence in the same transaction as a corpus write."""
    db.execute(update(User).where(User.id == owner_id).values(corpus_revision=User.corpus_revision + 1))
