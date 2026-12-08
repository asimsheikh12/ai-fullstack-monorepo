from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from core.rag.vectorstore import get_vectorstore

_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)


def split(text: str, source: str) -> list[Document]:
    return _splitter.split_documents([Document(page_content=text, metadata={"source": source})])


async def ingest_text(text: str, source: str) -> int:
    """Chunk, embed and store a document. Returns the number of chunks written."""
    chunks = split(text, source)
    if chunks:
        store = await get_vectorstore()
        await store.aadd_documents(chunks)
    return len(chunks)
