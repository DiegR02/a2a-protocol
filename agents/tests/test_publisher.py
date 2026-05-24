import unittest
from unittest.mock import Mock, patch

from agents.runtime.publisher.agent import _extract_proposals, _publish_repo


class PublisherTests(unittest.TestCase):

    def test_extracts_proposals_from_pipeline_output(self):
        payload = {
            "advisor": {
                "proposals": [
                    {"repo": "sample-repo"},
                ]
            }
        }

        self.assertEqual(_extract_proposals(payload), [{"repo": "sample-repo"}])

    def test_extracts_proposals_from_advisor_payload(self):
        payload = {
            "updates": [
                {"repo": "sample-repo"},
            ]
        }

        self.assertEqual(_extract_proposals(payload), [{"repo": "sample-repo"}])

    def test_skips_profile_repository_publish(self):
        proposal = {
            "repo": "dieg-r02",
            "full_name": "DiegR02/dieg-r02",
            "branch": "feature/repository-refresh-2026-05-24",
            "proposed_name": "dieg-r02",
        }

        with patch("agents.runtime.publisher.agent.is_profile_repository", return_value=True):
            result = _publish_repo(Mock(), proposal)

        self.assertEqual(result["status"], "skipped")
        self.assertFalse(result["readme_applied"])
        self.assertFalse(result["metadata_updated"])
        self.assertFalse(result["renamed"])


if __name__ == "__main__":
    unittest.main()
