from langchain_core.tools import BaseTool

from core.tools.retrieval import search_documents
from core.tools.time import current_time

DEFAULT_TOOLS: list[BaseTool] = [search_documents, current_time]
