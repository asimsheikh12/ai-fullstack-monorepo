from langchain_core.tools import tool

from core.config import get_settings
from core.rag.vectorstore import get_vectorstore


@tool
async def search_documents(query: str) -> str:
    """Search the user's uploaded documents and return the most relevant passages."""
    store = await get_vectorstore()
    docs = await store.asimilarity_search(query, k=get_settings().retriever_k)
    if not docs:
        return "No matching documents found."
    return "\n\n".join(f"[{d.metadata.get('source', 'unknown')}]\n{d.page_content}" for d in docs)
