import os
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

SPECS_ROOT = PROJECT_ROOT / "specs"
WORKSPACE_ROOT = Path(os.getenv("WORKSPACE_ROOT", str(PROJECT_ROOT / "workspace")))

if not WORKSPACE_ROOT.is_absolute():
    WORKSPACE_ROOT = (PROJECT_ROOT / WORKSPACE_ROOT).resolve()
else:
    WORKSPACE_ROOT = WORKSPACE_ROOT.resolve()


def ensure_workspace() -> None:
    WORKSPACE_ROOT.mkdir(parents=True, exist_ok=True)
