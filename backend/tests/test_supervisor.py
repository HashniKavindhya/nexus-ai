
import unittest

from app.agents.supervisor import (
    route_after_verification,
    route_after_retrieval,
    route_after_revision
)


class TestSupervisor(unittest.TestCase):

    def test_approved_answer(self):

        state = {
            "approved": True,
            "revision_count": 0
        }

        self.assertEqual(
            route_after_verification(state),
            "reporter"
        )

    def test_revision_required(self):

        state = {
            "approved": False,
            "revision_count": 0
        }

        self.assertEqual(
            route_after_verification(state),
            "revision"
        )

    def test_revision_limit(self):

        state = {
            "approved": False,
            "revision_count": 1
        }

        self.assertEqual(
            route_after_verification(state),
            "reporter"
        )

    def test_no_evidence(self):

        state = {
            "source_map": {}
        }

        self.assertEqual(
            route_after_retrieval(state),
            "reporter"
        )

    def test_analysis_route(self):

        state = {
            "source_map": {"S1": {}},
            "requires_analysis": True
        }

        self.assertEqual(
            route_after_retrieval(state),
            "analyst"
        )

    def test_research_route(self):

        state = {
            "source_map": {"S1": {}},
            "requires_analysis": False
        }

        self.assertEqual(
            route_after_retrieval(state),
            "researcher"
        )

    def test_analysis_revision(self):

        self.assertEqual(
            route_after_revision({
                "requires_analysis": True
            }),
            "analyst"
        )


if __name__ == "__main__":
    unittest.main()
