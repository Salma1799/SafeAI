import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("SAFEAI_WEATHER_FIXTURE", "1")
os.environ.setdefault("SAFEAI_DB", ":memory:")
