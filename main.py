import shutil
import os
from langchain_community.callbacks.fiddler_callback import MODEL_NAME
from openai import OpenAI
from fastapi import FastAPI,UploadFile,File
from pydantic import BaseModel
from rag import build_vector_db,search_docs
app = FastAPI(title="Local AI Agent API")
client =OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama"
)
MODEL_NAME="qwen3:4b"

class ChatRequest(BaseModel):
    message: str

class BuildDBRequest(BaseModel):
    file_path: str

@app.post("/build_rag")
def build_rag(req: BuildDBRequest):
    result = build_vector_db(req.file_path)
    return {
        "message": "RAG database built successfully",
        "details": result
    }

@app.post("/rag-chat")
def rag_chat(req: ChatRequest):
    docs = search_docs(req.message, k=3)

    context = "\n\n".join([
        f"来源：{doc['source']}，页码：{doc['page']}\n内容：{doc['content']}"
        for doc in docs
    ])

    prompt = f"""
你是一个严谨的 PDF 文档问答助手。

请根据下面检索到的 PDF 内容回答用户问题。
如果资料中没有明确答案，请直接说：资料中没有找到明确答案。
不要编造 PDF 中不存在的信息。

检索资料：
{context}

用户问题：
{req.message}
"""

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": "你是一个严谨的 RAG 文档问答助手，只根据给定资料回答。"
            },
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    return {
        "answer": response.choices[0].message.content,
        "sources": docs
    }
UPLOAD_DIR ="./uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)
@app.post("/upload-pdf")
async def upload_pdf(req: UploadFile):
    if not req.filename.lower().endswith(".pdf"):
        return {"error": "Only PDF files are allowed."}
    file_path = os.path.join(UPLOAD_DIR, req.filename)
    with open(file_path, "wb") as f:
        shutil.copyfileobj(req.file, f)
    result = build_vector_db(file_path)
    return {
        "message": "File uploaded and RAG database built successfully",
        "details": result,
        "file_path": file_path
    }

@app.post("/clear-db")
def clear_db():
    if os.path.exists("./chroma_db"):
        shutil.rmtree("./chroma_db")
    return {"message": "RAG database cleared successfully"}

