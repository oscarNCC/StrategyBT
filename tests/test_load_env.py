from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from StrategyBT.config.env import load_env_file


class LoadEnvTests(unittest.TestCase):
    def test_load_env_file_sets_missing_variable(self) -> None:
        key = "STRATEGYBT_TEST_ENV_KEY"
        old = os.environ.pop(key, None)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                env_path = Path(tmp) / ".env"
                env_path.write_text(f'{key}="test-value-123"\n', encoding="utf-8")
                load_env_file(env_path)
                self.assertEqual(os.environ.get(key), "test-value-123")
        finally:
            if old is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = old

    def test_load_env_file_does_not_override_existing(self) -> None:
        key = "STRATEGYBT_TEST_ENV_KEY"
        old = os.environ.get(key)
        os.environ[key] = "existing"
        try:
            with tempfile.TemporaryDirectory() as tmp:
                env_path = Path(tmp) / ".env"
                env_path.write_text(f"{key}=from-file\n", encoding="utf-8")
                load_env_file(env_path)
                self.assertEqual(os.environ.get(key), "existing")
        finally:
            if old is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = old

    def test_load_env_file_missing_path_is_noop(self) -> None:
        load_env_file(Path("/nonexistent/path/.env"))


if __name__ == "__main__":
    unittest.main()
