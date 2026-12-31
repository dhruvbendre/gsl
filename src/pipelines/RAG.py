import os
import uuid

import chromadb
import streamlit as st
from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2

PDF_FOLDER = "src/database"
MODEL = "openai/gpt-oss-120b"
BATCH_SIZE = 100


def load_all_pdfs(folder_path=PDF_FOLDER):
    """Return one (text, metadata) pair per PDF page."""
    from pypdf import PdfReader

    pages = []
    for filename in sorted(os.listdir(folder_path)):
        if filename.lower().endswith(".pdf"):
            reader = PdfReader(os.path.join(folder_path, filename))
            for number, page in enumerate(reader.pages):
                pages.append((page.extract_text(), {"source": filename, "page": number}))
    return pages


def split_docs(pages, chunk_size=600, chunk_overlap=100):
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    return splitter.create_documents([text for text, _ in pages], [meta for _, meta in pages])


class EmbeddingManager:
    """all-MiniLM-L6-v2 through chromadb's ONNX build: the same model without torch."""

    def __init__(self):
        self.model = ONNXMiniLM_L6_V2()

    def generate_embeddings(self, texts):
        return self.model(texts)


class VectorStoreManager:
    def __init__(self, persist_directory=PDF_FOLDER, collection_name="pdf_documents"):
        self.client = chromadb.PersistentClient(path=persist_directory)
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def add_documents(self, documents, embeddings):
        if len(documents) != len(embeddings):
            raise ValueError("num of documents does not match num of embeddings")

        ids = [f"doc_{uuid.uuid4()}" for _ in documents]
        texts = [doc.page_content for doc in documents]
        metadatas = [doc.metadata for doc in documents]

        for start in range(0, len(ids), BATCH_SIZE):
            batch = slice(start, start + BATCH_SIZE)
            self.collection.add(
                ids=ids[batch],
                documents=texts[batch],
                metadatas=metadatas[batch],
                embeddings=embeddings[batch],
            )


class RAGRetriever:
    def __init__(self, embedding_manager, vector_store):
        self.embedding_manager = embedding_manager
        self.vector_store = vector_store

    def retrieve(self, query, top_k=5):
        """Return the top_k closest chunks, best first."""
        results = self.vector_store.collection.query(
            query_embeddings=self.embedding_manager.generate_embeddings([query]),
            n_results=top_k,
        )
        return results["documents"][0]


def generate_output(query, retriever, client, top_k=3):
    context = "\n\n".join(retriever.retrieve(query=query, top_k=top_k))

    if not context:
        return "I couldn't find any relevant information in the documents."

    prompt = f"""
You are a helpful assistant.

Answer ONLY using the provided context.

CONTEXT:
{context}

QUESTION:
{query}

If the answer is not present in the context,
say:
'I could not find that information in the documents.'
"""

    try:
        completion = client.chat.completions.create(
            model=MODEL,
            reasoning_effort="low",
            messages=[
                {
                    "role": "system",
                    "content": "You answer questions using provided documents only."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )
        answer = completion.choices[0].message.content
    except Exception as e:
        print(f"Groq request failed: {type(e).__name__}: {e}")
        if getattr(e, "status_code", None) == 429:
            return "The assistant is busy right now. Please wait a minute and ask again."
        return "Sorry, the assistant is not available right now. Please try again later."

    return answer or "Sorry, I could not write an answer. Please try asking again."


@st.cache_resource
def initialize_rag():
    embedding_manager = EmbeddingManager()
    vector_store = VectorStoreManager()

    if vector_store.collection.count() == 0:
        chunks = split_docs(load_all_pdfs())
        embeddings = embedding_manager.generate_embeddings([c.page_content for c in chunks])
        vector_store.add_documents(chunks, embeddings)

    return RAGRetriever(embedding_manager, vector_store)
