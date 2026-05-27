import json
import os
import shutil

from fastapi import FastAPI, File, UploadFile
from openai import OpenAI
from pydantic import BaseModel
from dotenv import load_dotenv
from rag import build_vector_db, search_docs
from tools import TOOLS, TOOL_SCHEMAS

load_dotenv()

MODEL_NAME = os.getenv("MODEL_NAME", "qwen3:4b")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1")
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./uploads")

app = FastAPI(
    title="Local AI Agent for Document and Code Analysis",
    description="本地 AI Agent 文档与代码分析平台",
    version="0.1.0"
)
client = OpenAI(
    base_url=OLLAMA_BASE_URL,
    api_key="ollama"
)

class ChatRequest(BaseModel):
    message: str

class BuildDBRequest(BaseModel):
    file_path: str

class AgentRequest(BaseModel):
    message: str

class ProjectAnalyzeRequest(BaseModel):
    directory: str = "."
    max_depth: int = 4

@app.post("/chat")
def chat(req: ChatRequest):
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": "你是一个本地 AI 助手，回答要简洁、准确。"
            },
            {
                "role": "user",
                "content": req.message
            }
        ]
    )

    return {
        "message": req.message,
        "answer": response.choices[0].message.content
    }

@app.post("/build_rag")
@app.post("/build-rag")
def build_rag(req: BuildDBRequest):
    result = build_vector_db(req.file_path)
    return {
        "message": "RAG database built successfully",
        "details": result
    }

@app.post("/rag-chat")
@app.post("/api/rag/chat")
def rag_chat(req: ChatRequest):
    docs = search_docs(req.message, top_k=3)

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

os.makedirs(UPLOAD_DIR, exist_ok=True)
@app.post("/upload-pdf")
@app.post("/api/upload/pdf")
async def upload_pdf(req: UploadFile = File(...)):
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


def choose_tool(user_message: str):
    tool_prompt = f"""
你是一个 AI 代码项目分析 Agent 的工具选择器。

你可以使用以下工具：
{json.dumps(TOOL_SCHEMAS, ensure_ascii=False, indent=2)}

请根据用户问题判断是否需要调用工具。

选择原则：
1. 用户要求完整分析项目时，优先使用 analyze_project。
2. 用户询问项目结构、有哪些文件、项目规模时，优先使用 scan_project_tree。
3. 用户询问某个函数、类、接口、变量在哪里时，优先使用 search_code。
4. 用户询问某个 Python 文件结构时，优先使用 inspect_python_file。
5. 用户要求解释某个具体文件内容时，优先使用 read_file。
6. 用户询问 README、依赖、入口、配置等关键文件时，优先使用 read_key_project_files。
7. 用户询问知识库、PDF、文档内容时，才使用 search_pdf_knowledge 或 RAG 相关工具。
8. 不确定时，先选择最能补充上下文的一个工具。

你必须只输出 JSON，不要输出解释，不要使用 Markdown。

输出格式必须是：

如果需要工具：
{{
  "need_tool": true,
  "tool_name": "工具名称",
  "arguments": {{
    "参数名": "参数值"
  }}
}}

如果不需要工具：
{{
  "need_tool": false,
  "tool_name": "none",
  "arguments": {{}}
}}

用户问题：
{user_message}
"""

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": "你只负责选择工具，并且只能输出严格 JSON。"
            },
            {
                "role": "user",
                "content": tool_prompt
            }
        ]
    )

    raw = response.choices[0].message.content.strip()

    try:
        return json.loads(raw)
    except Exception:
        return {
            "need_tool": False,
            "tool_name": "none",
            "arguments": {},
            "raw_output": raw,
            "error": "模型没有输出合法 JSON"
        }

def execute_tool(tool_name: str, arguments: dict):
    if tool_name not in TOOLS:
        return {
            "success": False,
            "error": f"未知工具：{tool_name}"
        }

    try:
        tool_func = TOOLS[tool_name]
        return tool_func(**arguments)

    except TypeError as e:
        return {
            "success": False,
            "error": f"工具参数错误：{str(e)}"
        }

    except Exception as e:
        return {
            "success": False,
            "error": f"工具执行失败：{str(e)}"
        }

@app.post("/clear-db")
@app.post("/clear-rag")
def clear_db():
    if os.path.exists("./chroma_db"):
        shutil.rmtree("./chroma_db")
    return {"message": "RAG database cleared successfully"}

@app.post("/analyze-project")
def analyze_project_endpoint(req: ProjectAnalyzeRequest):
    result = execute_tool(
        "analyze_project",
        {
            "directory": req.directory,
            "max_depth": req.max_depth
        }
    )
    return result

# @app.post("/agent-chat")
# def agent_chat(req: AgentRequest):
#     user_message = req.message
#
#     if "几点" in user_message or "时间" in user_message:
#         tool_result = get_current_time()
#         tool_name = "get_current_time"
#
#     elif "计算" in user_message:
#         expression = user_message.replace("帮我计算", "").replace("计算", "").strip()
#         tool_result = calculate(expression)
#         tool_name = "calculate"
#
#     elif "文件" in user_message or "目录" in user_message:
#         tool_result = list_files("./docs")
#         tool_name = "list_files"
#
#     else:
#         tool_result = "不需要调用工具。"
#         tool_name = "none"
#
#     prompt = f"""
# 用户问题：
# {user_message}
#
# 工具名称：
# {tool_name}
#
# 工具返回结果：
# {tool_result}
#
# 请根据工具结果，给用户一个自然、简洁的回答。
# """
#
#     response = client.chat.completions.create(
#         model=MODEL_NAME,
#         messages=[
#             {
#                 "role": "system",
#                 "content": "你是一个可以使用工具结果回答问题的 AI Agent。"
#             },
#             {
#                 "role": "user",
#                 "content": prompt
#             }
#         ]
#     )
#
#     return {
#         "tool_name": tool_name,
#         "tool_result": tool_result,
#         "answer": response.choices[0].message.content
#     }

@app.post("/agent-chat-v2")
@app.post("/agent-chat-v2/")
@app.post("/agent_chat_v2")
@app.post("/code-agent-chat")
@app.post("/api/chat")
@app.post("/api/agent/chat")
@app.post("/api/project/analyze")
def agent_chat_v2(req: AgentRequest):
    user_message = req.message

    tool_decision = choose_tool(user_message)

    need_tool = tool_decision.get("need_tool", False)
    tool_name = tool_decision.get("tool_name", "none")
    arguments = tool_decision.get("arguments", {})

    if need_tool and tool_name in TOOLS:
        tool_result = execute_tool(tool_name, arguments)
    else:
        tool_result = {
            "success": True,
            "message": "不需要调用工具"
        }

    final_prompt = f"""
用户问题：
{user_message}

工具选择结果：
{json.dumps(tool_decision, ensure_ascii=False, indent=2)}

工具执行结果：
{json.dumps(tool_result, ensure_ascii=False, indent=2)}

请根据以上信息，给用户一个自然、简洁、准确的回答。
如果用户在做代码项目分析，请尽量给出文件路径、函数名、接口名等具体定位信息。
如果工具执行失败，请说明失败原因。
"""

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": "你是一个 AI Agent，会根据工具执行结果回答用户问题。"
            },
            {
                "role": "user",
                "content": final_prompt
            }
        ]
    )

    return {
        "user_message": user_message,
        "tool_decision": tool_decision,
        "tool_result": tool_result,
        "answer": response.choices[0].message.content
    }
