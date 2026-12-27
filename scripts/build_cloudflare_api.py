"""Copy only API source and prompt resources into pywrangler's vendor bundle.

Wrangler runs this after pywrangler sync installs third-party dependencies into
python_modules. No credentials, frontend, datasets, or evaluation results are copied.
"""

from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]
RUNTIME_FILES = (
    "api/__init__.py",
    "api/api.py",
    "api/config.py",
    "api/models/email_classification.py",
    "api/routers/__init__.py",
    "api/routers/email_classification.py",
    "app/__init__.py",
    "app/features/__init__.py",
    "app/features/email_classification.py",
    "app/prompts/email_classification/second.yml",
)


def build(root: Path = ROOT) -> None:
    vendor = root / "python_modules"
    # Remove only this project's previously generated copies, not dependencies.
    for package in ("api", "app"):
        target = vendor / package
        if target.exists():
            shutil.rmtree(target)
    for relative in RUNTIME_FILES:
        target = vendor / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / relative, target)
    # Ensure the models folder is importable as a regular vendored package.
    (vendor / "api/models/__init__.py").touch()
    entrypoint = root / ".cloudflare/api/worker.py"
    entrypoint.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / "worker.py", entrypoint)
    print("Packaged API source and prompts for Cloudflare.")


if __name__ == "__main__":
    build()
