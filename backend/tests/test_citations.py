import pytest

from app.schemas import LLMAnswer

from app.services.citation_service import (
    extract_inline_citations,
    normalize_source_id,
    validate_citations
)


def test_single_citation():

    assert extract_inline_citations(
        "Research findings [S1]."
    ) == {"S1"}


def test_grouped_citations():

    assert extract_inline_citations(
        "Research findings [S1, S2]."
    ) == {"S1", "S2"}


def test_multiple_citations():

    assert extract_inline_citations(
        "Research findings [S1][S3]."
    ) == {"S1", "S3"}


def test_normalization():

    assert normalize_source_id("[s1]") == "S1"


def test_invalid_source():

    answer = LLMAnswer(
        answer="Research findings [S9].",
        citations=["S9"],
        insufficient_evidence=False
    )

    with pytest.raises(ValueError):

        validate_citations(
            answer,
            {"S1": {}}
        )


def test_missing_citations():

    answer = LLMAnswer(
        answer="Research findings.",
        citations=[],
        insufficient_evidence=False
    )

    with pytest.raises(ValueError):

        validate_citations(answer, {})


def test_insufficient_evidence():

    answer = LLMAnswer(
        answer="Insufficient evidence.",
        citations=[],
        insufficient_evidence=True
    )

    assert validate_citations(
        answer, {}
    ) == []