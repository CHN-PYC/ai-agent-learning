import os

from dotenv import load_dotenv
from langchain_community.document_loaders import  PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings

load_dotenv()

DB_DIR = os.getenv("CHROMA_DB_DIR", "./chroma_db")
MODULE_NAME = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

def get_embeddings():
    return HuggingFaceEmbeddings(model_name=MODULE_NAME)

def load_file(file_path:str):
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")
    if file_path.lower().endswith(".pdf"):
        loader=PyPDFLoader(file_path)
        return loader.load()
    elif file_path.lower().endswith(".txt"):
        loader=TextLoader(file_path, encoding="utf-8")
        return loader.load()
    else:
        return ValueError(f"Unsupported file type: {file_path}")

def build_vector_db(file_path:str):
    documents = load_file(file_path)
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=100)
    chunks = splitter.split_documents(documents)

    embeddings = get_embeddings()
    vector_db = Chroma.from_documents(
        chunks,
        embeddings,
        persist_directory=DB_DIR)
    if (hasattr(vector_db, "vectors")):
            vector_db.vectors.persist()
    return {
        "file_path": file_path,
        "page_or_doc": len(documents),
        "chunks": len(chunks)
    }
def search_docs(query:str, top_k=3):
    embeddings = get_embeddings()
    vector_db = Chroma(
        collection_name="default",
        embedding_function=embeddings,
        persist_directory=DB_DIR
    )
    results = vector_db.similarity_search(query, k=top_k)
    docs =[]
    for doc in results:
        source=doc.metadata.get("source", "unknown")
        page = doc.metadata.get("page", "unknown")
        docs.append({
            "content": doc.page_content,
            "source": source,
            "page": page
        })
    return docs
