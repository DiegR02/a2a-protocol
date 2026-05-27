import unittest

from agents.runtime.advisor.agent import build_advisor_payload


class AdvisorTests(unittest.TestCase):

    def test_skips_repo_without_readme_or_metadata_actions(self):
        orchestrated = {
            "scanner": [
                {
                    "name": "complete-repo",
                    "full_name": "owner/complete-repo",
                    "html_url": "https://github.com/owner/complete-repo",
                    "clone_url": "https://github.com/owner/complete-repo.git",
                    "default_branch": "main",
                    "language": "Python",
                    "days_since_update": 5,
                    "has_description": True,
                    "has_topics": True,
                    "has_readme": True,
                    "is_archived": False,
                }
            ],
            "classifier": [
                {
                    "name": "complete-repo",
                    "category": "template",
                    "recommendations": [],
                }
            ],
            "planner": [
                {
                    "name": "complete-repo",
                    "category": "template",
                    "priority": "low",
                    "actions": [],
                    "reason": "No immediate action required.",
                }
            ],
        }

        result = build_advisor_payload(orchestrated)

        self.assertEqual(result["updates"], [])
        self.assertEqual(result["skipped"][0]["repo"], "complete-repo")

    def test_builds_workspace_proposal_with_clone_url(self):
        orchestrated = {
            "scanner": [
                {
                    "name": "sample-repo",
                    "full_name": "owner/sample-repo",
                    "html_url": "https://github.com/owner/sample-repo",
                    "clone_url": "https://github.com/owner/sample-repo.git",
                    "default_branch": "main",
                    "language": "Python",
                    "days_since_update": 30,
                    "has_description": False,
                    "has_topics": False,
                    "has_readme": True,
                    "is_archived": False,
                }
            ],
            "classifier": [
                {
                    "name": "sample-repo",
                    "category": "experiment",
                    "recommendations": ["add_description", "add_topics"],
                    "evidence": {
                        "frameworks": ["python"],
                        "project_kind_signals": ["automation"],
                        "quality_signals": [],
                        "suggested_topics": ["python", "automation"],
                        "structure_summary": {
                            "sample_paths": ["README.md", "src/main.py"],
                        },
                    },
                }
            ],
            "planner": [
                {
                    "name": "sample-repo",
                    "category": "experiment",
                    "priority": "medium",
                    "actions": ["add_description", "add_topics"],
                    "reason": "Missing metadata.",
                }
            ],
        }

        result = build_advisor_payload(orchestrated)
        proposal = result["updates"][0]

        self.assertEqual(proposal["repo"], "sample-repo")
        self.assertEqual(proposal["clone_url"], "https://github.com/owner/sample-repo.git")
        self.assertTrue(proposal["branch"].startswith("feature/repository-refresh-"))
        self.assertFalse(proposal["safety"]["can_push_branch"])
        self.assertEqual(proposal["proposed_name"], "sample-repo")
        self.assertEqual(
            [file_plan["path"] for file_plan in proposal["files"]],
            ["README.md"],
        )
        self.assertEqual(proposal["metadata"]["proposed_name"], "sample-repo")
        self.assertEqual(proposal["evidence"]["structure_summary"]["sample_paths"], ["README.md", "src/main.py"])
        self.assertIn("src/main.py", proposal["files"][0]["content"])

    def test_builds_rename_proposal_for_nonstandard_name(self):
        orchestrated = {
            "scanner": [
                {
                    "name": "LaravelPHP_OnlineStore",
                    "full_name": "owner/LaravelPHP_OnlineStore",
                    "html_url": "https://github.com/owner/LaravelPHP_OnlineStore",
                    "clone_url": "https://github.com/owner/LaravelPHP_OnlineStore.git",
                    "default_branch": "main",
                    "language": "PHP",
                    "days_since_update": 6,
                    "has_description": True,
                    "has_topics": False,
                    "has_readme": True,
                    "is_archived": False,
                }
            ],
            "classifier": [
                {
                    "name": "LaravelPHP_OnlineStore",
                    "category": "experiment",
                    "recommendations": ["add_topics", "normalize_name"],
                }
            ],
            "planner": [
                {
                    "name": "LaravelPHP_OnlineStore",
                    "category": "experiment",
                    "priority": "low",
                    "actions": ["add_topics", "normalize_name"],
                    "reason": "Missing metadata.",
                }
            ],
        }

        proposal = build_advisor_payload(orchestrated)["updates"][0]

        self.assertEqual(proposal["proposed_name"], "laravel-online-store")
        self.assertTrue(proposal["rename_required"])


if __name__ == "__main__":
    unittest.main()
