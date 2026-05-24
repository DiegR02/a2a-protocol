import os
import unittest
import importlib
from unittest.mock import patch


class ProfileRepositoryFilterTests(unittest.TestCase):

    def reload_config(self):
        from agents.core import workspace_config

        return importlib.reload(workspace_config)

    def test_detects_exact_profile_repository_name(self):
        with patch.dict(os.environ, {"GITHUB_USERNAME": "DiegR02"}, clear=False):
            workspace_config = self.reload_config()

            self.assertTrue(workspace_config.is_profile_repository("DiegR02"))

    def test_detects_normalized_profile_repository_name(self):
        with patch.dict(os.environ, {"GITHUB_USERNAME": "DiegR02"}, clear=False):
            workspace_config = self.reload_config()

            self.assertTrue(workspace_config.is_profile_repository("dieg-r02"))

    def test_does_not_match_regular_repository(self):
        with patch.dict(os.environ, {"GITHUB_USERNAME": "DiegR02"}, clear=False):
            workspace_config = self.reload_config()

            self.assertFalse(workspace_config.is_profile_repository("java-spring-blog"))

    def test_empty_target_repository_filter_allows_any_repository(self):
        with patch.dict(os.environ, {"TARGET_REPOSITORIES": ""}, clear=False):
            workspace_config = self.reload_config()

            self.assertTrue(
                workspace_config.is_target_repository(
                    "laravel-online-store",
                    "DiegR02/laravel-online-store",
                )
            )

    def test_target_repository_filter_matches_name_or_full_name(self):
        with patch.dict(
            os.environ,
            {"TARGET_REPOSITORIES": "laravel-online-store,DiegR02/k6-foundation"},
            clear=False,
        ):
            workspace_config = self.reload_config()

            self.assertTrue(
                workspace_config.is_target_repository(
                    "laravel-online-store",
                    "DiegR02/laravel-online-store",
                )
            )
            self.assertTrue(
                workspace_config.is_target_repository(
                    "k6-foundation",
                    "DiegR02/k6-foundation",
                )
            )
            self.assertFalse(
                workspace_config.is_target_repository(
                    "java-spring-blog",
                    "DiegR02/java-spring-blog",
                )
            )

    def test_target_repository_filter_accepts_git_suffix(self):
        with patch.dict(
            os.environ,
            {"TARGET_REPOSITORIES": "DiegR02/laravel-online-store.git"},
            clear=False,
        ):
            workspace_config = self.reload_config()

            self.assertTrue(
                workspace_config.is_target_repository(
                    "laravel-online-store",
                    "DiegR02/laravel-online-store",
                )
            )


if __name__ == "__main__":
    unittest.main()
