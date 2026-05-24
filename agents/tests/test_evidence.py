import unittest

from agents.runtime.evidence.agent import build_repository_evidence


class EvidenceTests(unittest.TestCase):

    def test_detects_laravel_web_application(self):
        evidence = build_repository_evidence(
            {"name": "laravel-online-store", "language": "PHP", "has_topics": True, "has_readme": True},
            root_files=["composer.json", "artisan", "app", "routes", "README.md"],
            readme_text="Online store built with Laravel for products and carts.",
            manifest_contents={"composer.json": '{"require":{"laravel/framework":"^10.0"}}'},
            tree_paths=[
                "app/Http/Controllers/ProductController.php",
                "routes/web.php",
                "resources/views/products/index.blade.php",
                "tests/Feature/ProductTest.php",
            ],
        )

        self.assertIn("laravel", evidence["frameworks"])
        self.assertIn("web-application", evidence["project_kind_signals"])
        self.assertIn("laravel", evidence["suggested_topics"])
        self.assertIn("routes/web.php", evidence["structure_summary"]["sample_paths"])

    def test_detects_learning_repository(self):
        evidence = build_repository_evidence(
            {"name": "testing-ejercicios", "language": "Java", "has_topics": False, "has_readme": True},
            root_files=["pom.xml", "README.md"],
            readme_text="Ejercicios de testing con JUnit.",
            manifest_contents={"pom.xml": "<artifactId>junit</artifactId>"},
            tree_paths=["src/test/java/CalculatorTest.java", "README.md"],
        )

        self.assertIn("exercise", evidence["learning_signals"])
        self.assertIn("learning-project", evidence["suggested_topics"])


if __name__ == "__main__":
    unittest.main()
