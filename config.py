# AFTER
from dotenv import load_dotenv
from pathlib import Path
import os

load_dotenv(Path(__file__).parent / ".env", override=True)
# --- LLM ---
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

# --- Search ---
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

# --- LangFuse ---
LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY")
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY")
LANGFUSE_HOST = os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")

# --- Telegram ---
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# --- ChromaDB ---
CHROMA_DB_PATH = os.getenv("CHROMA_DB_PATH", "./chroma_db")
RUNBOOKS_COLLECTION = "runbooks"
INCIDENTS_COLLECTION = "past_incidents"

# --- Agent config ---
MAX_LOG_CHARS = 3000        # Trim logs before sending to LLM (token safety)
MAX_SEARCH_RESULTS = 3      # Tavily results per query
TOP_K_RUNBOOKS = 3          # Top runbook chunks to retrieve
TOP_K_INCIDENTS = 3         # Top past incidents to retrieve