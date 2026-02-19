from typing import Sequence

from llama_index.core.node_parser import MarkdownNodeParser, SentenceSplitter
from llama_index.core.schema import BaseNode, Document

from application.interfaces import ISplitter


class KnowledgeSplitter(ISplitter[Document, BaseNode]):
    def __init__(self) -> None:
        self._md_parser = MarkdownNodeParser()
        self._generic_splitter = SentenceSplitter(chunk_size=512, chunk_overlap=50)

    def split_documents(
        self, 
        documents: Sequence[Document]
    ) -> Sequence[BaseNode]:
        all_nodes: list[BaseNode] = []        
        for doc in documents:
            file_name = str(doc.metadata.get("file_name", ""))
            is_md = file_name.lower().endswith(".md")
            parser = self._md_parser if is_md else self._generic_splitter
            nodes = parser.get_nodes_from_documents([doc])
            all_nodes.extend(nodes)
        return all_nodes