# scripts/

One-time and utility scripts. Not part of the main application.

## ingest_runbooks.py

Reads all `.md` files from `data/runbooks/`, chunks them into 400-character
overlapping segments, embeds them using HuggingFace `all-MiniLM-L6-v2`,
and stores them in ChromaDB.

**Run once before starting the app:**
```bash
python scripts/ingest_runbooks.py
```

Re-run any time you add new runbooks to `data/runbooks/`.
