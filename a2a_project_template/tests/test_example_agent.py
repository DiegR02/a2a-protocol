import unittest

from a2a_project_template.runtime.example_agent.agent import build_example_response


class ExampleAgentTests(unittest.TestCase):

    def test_build_example_response(self):
        result = build_example_response("hello")

        self.assertEqual(result["schema_version"], "1.0")
        self.assertEqual(result["agent"], "example_agent")
        self.assertEqual(result["received"], "hello")
        self.assertEqual(result["status"], "ok")


if __name__ == "__main__":
    unittest.main()
