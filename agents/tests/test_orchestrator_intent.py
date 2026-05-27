import unittest

from agents.runtime.orchestrator.intent import build_execution_plan, normalize_intent


class OrchestratorIntentTests(unittest.TestCase):

    def test_status_report_uses_only_reporting_steps(self):
        intent = normalize_intent(
            {
                "goal": "repository_status_report",
                "mode": "report_only",
            }
        )

        plan = build_execution_plan(intent)

        self.assertEqual(
            [step["agent"] for step in plan],
            ["scanner", "evidence", "classifier"],
        )
        self.assertIn("publish", intent["forbidden_operations"])

    def test_prepare_workspace_reaches_workspace_worker_without_publisher(self):
        intent = normalize_intent(
            {
                "goal": "prepare_workspace",
                "mode": "prepare_workspace",
            }
        )

        plan = build_execution_plan(intent)

        self.assertEqual(
            [step["agent"] for step in plan],
            [
                "scanner",
                "evidence",
                "classifier",
                "planner",
                "advisor",
                "workspace_worker",
            ],
        )
        self.assertNotIn("publisher", [step["agent"] for step in plan])

    def test_publish_goal_is_downgraded_without_publish_mode(self):
        intent = normalize_intent(
            {
                "goal": "publish_approved",
                "mode": "review_only",
            }
        )

        plan = build_execution_plan(intent)

        self.assertEqual(intent["goal"], "prepare_workspace")
        self.assertIn("publish", intent["forbidden_operations"])
        self.assertNotIn("publisher", [step["agent"] for step in plan])

    def test_explicit_publish_mode_can_reach_publisher(self):
        intent = normalize_intent(
            {
                "goal": "publish_approved",
                "mode": "publish_approved",
            }
        )

        plan = build_execution_plan(intent)

        self.assertEqual(plan[-1]["agent"], "publisher")
        self.assertNotIn("publish", intent["forbidden_operations"])
        self.assertNotIn("publisher", intent["requires_approval_before"])

    def test_llm_cannot_invent_allowed_operations(self):
        intent = normalize_intent(
            {
                "goal": "repository_status_report",
                "mode": "report_only",
                "allowed_operations": ["read_repository_status", "publish"],
            }
        )

        self.assertEqual(intent["allowed_operations"], ["scan", "inspect", "classify"])

    def test_mode_cannot_escalate_beyond_goal(self):
        intent = normalize_intent(
            {
                "goal": "cleanup_plan",
                "mode": "prepare_workspace",
            }
        )

        self.assertEqual(intent["mode"], "review_only")
        self.assertEqual(
            [step["agent"] for step in build_execution_plan(intent)],
            ["scanner", "evidence", "classifier", "planner"],
        )

    def test_llm_forbidden_operations_keep_default_safety_blocks(self):
        intent = normalize_intent(
            {
                "goal": "cleanup_plan",
                "mode": "review_only",
                "forbidden_operations": ["publish"],
            }
        )

        self.assertIn("publish", intent["forbidden_operations"])
        self.assertIn("rename", intent["forbidden_operations"])
        self.assertIn("archive", intent["forbidden_operations"])
        self.assertIn("delete", intent["forbidden_operations"])


if __name__ == "__main__":
    unittest.main()
