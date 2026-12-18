"""
config.py — Konfigurasi aplikasi dari environment variable.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
KNOWLEDGE_DIR = BASE_DIR / "knowledge"
PROMPTS_DIR = BASE_DIR / "prompts"

def _load_env_file(filepath: Path) -> None:
    """Muat variabel lingkungan dari file .env secara native tanpa dependency eksternal."""
    if not filepath.exists():
        return
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    key = key.strip()
                    val = val.strip().strip('"').strip("'")
                    if key and key not in os.environ:
                        os.environ[key] = val
    except Exception:
        pass


# Cari file .env di folder backend/ atau di root proyek
_load_env_file(BASE_DIR / ".env")
_load_env_file(BASE_DIR.parent / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini").lower()
LLM_MODEL = os.getenv("LLM_MODEL", "gemini-3.5-flash-lite")

MAX_MESSAGE_LENGTH = int(os.getenv("MAX_MESSAGE_LENGTH", "500"))
MAX_TURNS_PER_SESSION = int(os.getenv("MAX_TURNS_PER_SESSION", "30"))

CF_THRESHOLD_HIGH = float(os.getenv("CF_THRESHOLD_HIGH", "0.80"))
CF_THRESHOLD_MEDIUM = float(os.getenv("CF_THRESHOLD_MEDIUM", "0.60"))


def get_cf_label(cf: float) -> str:
    """Konversi nilai numerik CF menjadi label tingkat keyakinan sesuai threshold."""
    if cf >= CF_THRESHOLD_HIGH:
        return "Tinggi"
    elif cf >= CF_THRESHOLD_MEDIUM:
        return "Sedang"
    else:
        return "Rendah"

