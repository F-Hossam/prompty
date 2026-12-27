from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.build_cloudflare_api import RUNTIME_FILES, build


class CloudflareBundleTests(unittest.TestCase):
    def test_bundle_contains_only_explicit_runtime_files(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for relative in RUNTIME_FILES:
                file = root / relative
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text("runtime resource")
            (root / ".env").write_text("OPENAI_API_KEY=secret")
            (root / "worker.py").write_text("worker entrypoint")
            (root / "api/tests").mkdir()
            (root / "api/tests/unused.py").write_text("not runtime code")
            old = root / "python_modules/app/stale.py"
            old.parent.mkdir(parents=True)
            old.touch()
            dependency = root / "python_modules/dependency/__init__.py"
            dependency.parent.mkdir()
            dependency.write_text("keep dependency")
            build(root)
            names = {str(p.relative_to(root / "python_modules"))
                     for p in (root / "python_modules").rglob("*") if p.is_file()}
            self.assertEqual(names, set(RUNTIME_FILES) | {
                "api/models/__init__.py", "dependency/__init__.py",
            })
            self.assertFalse(old.exists())
            self.assertEqual(dependency.read_text(), "keep dependency")
            self.assertEqual((root / ".cloudflare/api/worker.py").read_text(), "worker entrypoint")


if __name__ == "__main__":
    unittest.main()
