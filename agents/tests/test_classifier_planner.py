import unittest

from agents.runtime.classifier.agent import classify_repo
from agents.runtime.planner.agent import plan_repo


class ClassifierPlannerTests(unittest.TestCase):

    def test_classifier_marks_old_repo_as_abandoned(self):
        repo = {
            "name": "old-project",
            "language": "Python",
            "days_since_update": 800,
            "has_description": True,
            "has_topics": True,
            "has_readme": True,
            "is_archived": False,
        }

        result = classify_repo(repo)

        self.assertEqual(result["category"], "abandoned")
        self.assertNotIn("consider_archive", result["recommendations"])

    def test_classifier_recommends_missing_metadata(self):
        repo = {
            "name": "demo_repo",
            "language": "Python",
            "days_since_update": 10,
            "has_description": False,
            "has_topics": False,
            "has_readme": False,
            "is_archived": False,
        }

        result = classify_repo(repo)

        self.assertEqual(result["category"], "experiment")
        self.assertEqual(
            result["recommendations"],
            [
                "add_readme",
                "add_description",
                "add_topics",
                "normalize_name",
            ],
        )

    def test_planner_prioritizes_abandoned_repo(self):
        repo = {
            "name": "old-project",
            "category": "abandoned",
            "days_since_update": 800,
            "recommendations": [],
        }

        result = plan_repo(repo)

        self.assertEqual(result["priority"], "high")
        self.assertEqual(result["actions"], [])

    def test_planner_keeps_complete_real_project(self):
        repo = {
            "name": "production-service",
            "category": "real_project",
            "days_since_update": 15,
            "recommendations": [],
        }

        result = plan_repo(repo)

        self.assertEqual(result["priority"], "low")
        self.assertEqual(result["actions"], ["keep_as_is"])

    def test_classifier_uses_evidence_for_learning_project(self):
        repo = {
            "name": "testing-ejercicios",
            "language": "Java",
            "days_since_update": 10,
            "has_description": True,
            "has_topics": True,
            "has_readme": True,
            "is_archived": False,
            "evidence": {
                "frameworks": [],
                "project_kind_signals": ["general-project"],
                "learning_signals": ["exercise"],
                "quality_signals": [],
                "missing_signals": [],
            },
        }

        result = classify_repo(repo)

        self.assertEqual(result["category"], "learning_project")
        self.assertEqual(result["portfolio_status"], "learning")


if __name__ == "__main__":
    unittest.main()
