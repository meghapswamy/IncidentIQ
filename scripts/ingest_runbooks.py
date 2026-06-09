import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__),"..")))

from pathlib import Path
from tools.chromadb_store import add_runbook_chunks, runbooks_count

RUNBOOKS_DIR = Path("data/runbooks")
CHUNK_SIZE = 400
CHUNK_OVERLAP=80

def chunk_text(text:str, source:str)->list[dict]:
    """Split a runbook into overlapping chunks"""
    chunks = []
    start=0
    idx=0
    while start<len(text):
        end=start+CHUNK_SIZE
        chunk =text[start:end]
        chunks.append({
            "id": f"{source}_chunk_{idx}",
            "text":chunk,
            "source":source
        })
        start+=CHUNK_SIZE - CHUNK_OVERLAP
        idx+=1
    return chunks

def ingest_all():
    md_files = list(RUNBOOKS_DIR.glob("*.md"))
    if not md_files:
        print(f"No .md files found in {RUNBOOKS_DIR}")
        return
    all_chunks=[]
    for filepath in md_files:
        text = filepath.read_text(encoding="utf-8")
        source = filepath.stem
        chunks = chunk_text(text,source)
        all_chunks.extend(chunks)
        print(f" {filepath.name} - > {len(chunks)} chunks")
    
    print(f"\nTotal chunks to embed: {len(all_chunks)}")
    add_runbook_chunks(all_chunks)
    print(f"ChromaDB runbooks collection now has {runbooks_count()} chunks")
    print("\n✅ Ingestion complete. ChromaDB is ready.")

if __name__=="__main__":
    print("IncidentIQ-Runbook Ingestion")
    ingest_all()