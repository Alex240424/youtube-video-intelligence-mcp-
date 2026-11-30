"""Architectural linter verifying core pure functions import no I/O, providers, or auth (NFR-TST-2, DR-1)."""

import ast
from pathlib import Path
import unittest


class TestCoreArchitecture(unittest.TestCase):
    def test_core_has_zero_forbidden_imports(self):
        core_dir = Path(__file__).resolve().parent.parent / "src" / "yt_mcp" / "core"
        py_files = list(core_dir.glob("*.py"))
        self.assertTrue(len(py_files) > 0, "No python files found in core directory")

        forbidden_prefixes = (
            "yt_mcp.providers",
            "yt_mcp.auth",
            "yt_mcp.services",
            "yt_mcp.tools",
            "youtube_mcp",
            "httpx",
            "http.client",
            "urllib.request",
            "socket",
            "sqlite3",
            "requests",
        )

        violations = []

        for pf in py_files:
            code = pf.read_text(encoding="utf-8")
            tree = ast.parse(code, filename=str(pf))

            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        for bad in forbidden_prefixes:
                            if alias.name.startswith(bad):
                                violations.append(f"{pf.name}: imports {alias.name}")
                elif isinstance(node, ast.ImportFrom):
                    mod = node.module or ""
                    for bad in forbidden_prefixes:
                        if mod.startswith(bad):
                            violations.append(f"{pf.name}: imports from {mod}")

        self.assertEqual(violations, [], f"Pure core violated architectural boundary: {violations}")


if __name__ == "__main__":
    unittest.main()
