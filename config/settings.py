"""
settings.py
-----------
Centralized configuration for the BCI AI Agent.
All environment variables and constants live here.
Import from this file everywhere else — never use os.getenv() directly.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file if present
load_dotenv()

# ─── Paths ────────────────────────────────────────────────────
BASE_DIR          = Path(__file__).parent.parent
DATA_DIR          = BASE_DIR / "data"
KNOWLEDGE_BASE_DIR = DATA_DIR / "knowledge_base"
VECTOR_DB_DIR     = DATA_DIR / "vectordb"

# ─── OpenAI ──────────────────────────────────────────────────
OPENAI_API_KEY    = os.getenv("OPENAI_API_KEY", "")
LLM_MODEL         = os.getenv("LLM_MODEL", "gpt-4o-mini")
EMBEDDING_MODEL   = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
LLM_TEMPERATURE   = float(os.getenv("LLM_TEMPERATURE", "0.2"))

# ─── RAG settings ────────────────────────────────────────────
CHUNK_SIZE        = int(os.getenv("CHUNK_SIZE", "600"))
CHUNK_OVERLAP     = int(os.getenv("CHUNK_OVERLAP", "80"))
RETRIEVAL_K       = int(os.getenv("RETRIEVAL_K", "4"))
SCORE_THRESHOLD   = float(os.getenv("SCORE_THRESHOLD", "0.3"))

# ─── App settings ────────────────────────────────────────────
DEBUG             = os.getenv("DEBUG", "false").lower() == "true"
LOG_LEVEL         = os.getenv("LOG_LEVEL", "INFO")
MAX_SESSION_AGE   = int(os.getenv("MAX_SESSION_AGE", "3600"))  # seconds

# ─── BCI Business Constants ──────────────────────────────────
COMPANY_PHONE     = "773-220-1653"
COMPANY_EMAIL     = "reservations@blackcarillinois.com"
COMPANY_WEBSITE   = "www.blackcarillinois.com"
COMPANY_NAME      = "BlackCarIllinois Limousine"

# ─── Validation ──────────────────────────────────────────────
def validate_config():
    """Check that required config is present at startup."""
    errors = []
    if not OPENAI_API_KEY:
        errors.append("OPENAI_API_KEY is not set")
    if not KNOWLEDGE_BASE_DIR.exists():
        errors.append(f"Knowledge base directory not found: {KNOWLEDGE_BASE_DIR}")
    if errors:
        raise EnvironmentError(
            "Configuration errors:\n" + "\n".join(f"  - {e}" for e in errors)
        )
