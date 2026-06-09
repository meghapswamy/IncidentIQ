import chromadb
from langchain_community.embeddings import HuggingFaceBgeEmbeddings
from config import CHROMA_DB_PATH, RUNBOOKS_COLLECTION, INCIDENTS_COLLECTION, TOP_K_INCIDENTS, TOP_K_RUNBOOKS

_hf_embeddings = HuggingFaceBgeEmbeddings(model_name="all-MiniLM-L6-v2")
 

def _embed(texts: list[str]) -> list[list[float]]:
    """Wrapper so ChromaDB gets plain float lists."""
    return _hf_embeddings.embed_documents(texts)


def _get_client():
    return chromadb.PersistentClient(path=CHROMA_DB_PATH)



def get_runbooks_collection():
    client = _get_client()
    return client.get_or_create_collection(name = RUNBOOKS_COLLECTION)


def add_runbook_chunks(chunks:list[dict]):
    """
    chunks: list of { "id": str, "text": str, "source": str }
    """
    col = get_runbooks_collection()
    texts = [c["text"]for c in chunks]
    embeddings = _embed(texts)
    col.add(
        ids=[c["id"]for c in chunks],
        documents=texts,
        embeddings=embeddings,
        metadatas=[{"source": c["source"]} for c in chunks]
    )
    print(f"[ChromaDB] Added {len(chunks)} runbook chunks")


def search_runbooks(query: str) -> list[dict]:
    """Returns top-K matching runbook chunks."""
    col = get_runbooks_collection()
    query_embedding = _hf_embeddings.embed_query(query)
    results = col.query(
        query_embeddings=[query_embedding],
        n_results=TOP_K_RUNBOOKS
    )
    output = []
    for i, doc in enumerate(results["documents"][0]):
        output.append({
            "text": doc,
            "source": results["metadatas"][0][i]["source"],
            "distance": results["distances"][0][i]
        })
    return output


def runbooks_count() -> int:
    return get_runbooks_collection().count()


# ── PAST INCIDENTS ───────────────────────────────────────────────────────────

def get_incidents_collection():
    client = _get_client()
    return client.get_or_create_collection(name=INCIDENTS_COLLECTION)


def add_past_incident(incident_id: str, summary: str, resolution: str):
    """Store a resolved incident so future runs learn from it."""
    col = get_incidents_collection()
    text = f"{summary}\n\nResolution: {resolution}"
    embedding = _embed([text])
    col.add(
        ids=[incident_id],
        documents=[text],
        embeddings=embedding,
        metadatas=[{"incident_id": incident_id}]
    )
    print(f"[ChromaDB] Stored past incident: {incident_id}")


def search_past_incidents(query: str) -> list[dict]:
    """Returns top-K similar past incidents."""
    col = get_incidents_collection()
    if col.count() == 0:
        return []
    query_embedding = _hf_embeddings.embed_query(query)
    results = col.query(
        query_embeddings=[query_embedding],
        n_results=min(TOP_K_INCIDENTS, col.count())
    )
    output = []
    for i, doc in enumerate(results["documents"][0]):
        output.append({
            "text": doc,
            "incident_id": results["metadatas"][0][i]["incident_id"],
            "distance": results["distances"][0][i]
        })
    return output