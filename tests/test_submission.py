import ast
import unittest
from pathlib import Path


class SubmissionContractTests(unittest.TestCase):
    def test_imports_use_only_course_libraries(self) -> None:
        submission = Path(__file__).resolve().parents[1] / "project_skeleton.py"
        tree = ast.parse(
            submission.read_text(encoding="utf-8"), filename=str(submission)
        )
        allowed = {"numpy", "pygame", "time"}

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                modules = ["." * node.level + (node.module or "")]
            else:
                continue

            for module in modules:
                with self.subTest(line=node.lineno, module=module):
                    self.assertIn(module.partition(".")[0], allowed)
