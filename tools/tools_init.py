"""
tools/
──────
External service wrappers used by the agent nodes.

Modules:
  chromadb_store.py  — ChromaDB read/write for runbooks and past incidents
                       Uses HuggingFace all-MiniLM-L6-v2 embeddings (local, no API cost)
  tavily_search.py   — Tavily web search wrapper (used by history_search_node)
  telegram_notify.py — Telegram Bot API: HITL approval request + resolution update
"""
