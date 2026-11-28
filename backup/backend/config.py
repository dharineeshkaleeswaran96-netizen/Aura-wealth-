"""Central configuration. Override with environment variables when needed."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("AURA_DATA_DIR", BASE_DIR / "data"))
FRONTEND_DIR = BASE_DIR / "frontend"

HOST = os.environ.get("AURA_HOST", "127.0.0.1")
PORT = int(os.environ.get("AURA_PORT", "5000"))
DEBUG = os.environ.get("AURA_DEBUG", "0") == "1"
FX_LIVE = os.environ.get("AURA_FX_LIVE", "1") == "1"   # set to 0 to force sample rates

CATEGORIES = [
    "SaaS & Technology",
    "Retail & E-commerce",
    "Professional Services",
    "Manufacturing & Supply",
    "Hospitality & Food",
]
