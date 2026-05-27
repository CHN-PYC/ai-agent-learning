import os
import re
import shutil
import ast
from datetime import datetime

from rag import DB_DIR, build_vector_db, search_docs


BASE_DIR = os.path.abspath(".")
IGNORED_DIRS = {
    ".git",
    ".idea",
    "__pycache__",
    ".venv",
    "venv",
    "env",
    "node_modules",
    "chroma_db",
    "uploads",
    "target",
    "build",
    "dist",
}
KEY_PROJECT_FILES = {
    "README.md",
    "requirements.txt",
    "main.py",
    "rag.py",
    "tools.py",
    "pom.xml",
    "build.gradle",
    "settings.gradle",
    "application.yml",
    "application.yaml",
    "application.properties",
    "package.json",
    "pyproject.toml",
}
CODE_EXTENSIONS = {
    ".py",
    ".js",
    ".ts",
    ".jsx",
    ".tsx",
    ".java",
    ".go",
    ".rs",
    ".c",
    ".cpp",
    ".h",
    ".hpp",
    ".cs",
    ".php",
    ".rb",
    ".md",
    ".txt",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".ini",
    ".env",
}


def is_safe_path(path: str) -> bool:
    abs_path = os.path.abspath(path)
    return os.path.commonpath([BASE_DIR, abs_path]) == BASE_DIR


def is_ignored_dir(dirname: str) -> bool:
    return dirname in IGNORED_DIRS or dirname.startswith(".")


def is_text_like_file(file_path: str) -> bool:
    _, ext = os.path.splitext(file_path)
    return ext.lower() in CODE_EXTENSIONS


def get_relative_depth(root_dir: str, current_dir: str) -> int:
    rel_path = os.path.relpath(current_dir, root_dir)
    if rel_path == ".":
        return 0
    return len(rel_path.split(os.sep))


def get_current_time():
    return {
        "success": True,
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }


def calculate(expression: str):
    try:
        if not re.fullmatch(r"[0-9+\-*/().\s]+", expression):
            return {
                "success": False,
                "error": "表达式包含非法字符，只允许数字和 + - * / ( )"
            }

        result = eval(expression, {"__builtins__": {}})

        return {
            "success": True,
            "expression": expression,
            "result": result
        }

    except Exception as e:
        return {
            "success": False,
            "error": f"计算失败：{str(e)}"
        }


def list_files(directory: str = "./docs"):
    try:
        if not is_safe_path(directory):
            return {
                "success": False,
                "error": "禁止访问项目目录外的路径"
            }

        if not os.path.exists(directory):
            return {
                "success": False,
                "error": f"目录不存在：{directory}"
            }

        if not os.path.isdir(directory):
            return {
                "success": False,
                "error": f"不是目录：{directory}"
            }

        files = os.listdir(directory)

        return {
            "success": True,
            "directory": directory,
            "files": files,
            "count": len(files)
        }

    except Exception as e:
        return {
            "success": False,
            "error": f"读取目录失败：{str(e)}"
        }


def read_file(file_path: str, max_chars: int = 5000):
    try:
        if not is_safe_path(file_path):
            return {
                "success": False,
                "error": "禁止访问项目目录外的文件"
            }

        if not os.path.exists(file_path):
            return {
                "success": False,
                "error": f"文件不存在：{file_path}"
            }

        if not os.path.isfile(file_path):
            return {
                "success": False,
                "error": f"不是文件：{file_path}"
            }

        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read(max_chars)

        return {
            "success": True,
            "file_path": file_path,
            "content": content,
            "truncated": len(content) >= max_chars
        }

    except UnicodeDecodeError:
        return {
            "success": False,
            "error": "文件编码不是 UTF-8，暂时无法读取"
        }

    except Exception as e:
        return {
            "success": False,
            "error": f"读取文件失败：{str(e)}"
        }


def get_project_overview(directory: str = ".", max_files: int = 200, max_depth: int = 5):
    try:
        if not is_safe_path(directory):
            return {
                "success": False,
                "error": "禁止访问项目目录外的路径"
            }

        root_dir = os.path.abspath(directory)
        max_files = int(max_files)
        max_depth = int(max_depth)
        files = []
        extension_stats = {}
        total_lines = 0

        for current_dir, dirnames, filenames in os.walk(root_dir):
            dirnames[:] = [name for name in dirnames if not is_ignored_dir(name)]
            if get_relative_depth(root_dir, current_dir) >= max_depth:
                dirnames[:] = []

            for filename in filenames:
                file_path = os.path.join(current_dir, filename)
                rel_path = os.path.relpath(file_path, BASE_DIR)
                _, ext = os.path.splitext(filename)
                ext = ext.lower() or "[no extension]"
                extension_stats[ext] = extension_stats.get(ext, 0) + 1

                line_count = None
                if is_text_like_file(file_path):
                    try:
                        with open(file_path, "r", encoding="utf-8") as f:
                            line_count = sum(1 for _ in f)
                        total_lines += line_count
                    except UnicodeDecodeError:
                        line_count = "non-utf8"

                files.append({
                    "path": rel_path,
                    "extension": ext,
                    "lines": line_count
                })

                if len(files) >= max_files:
                    return {
                        "success": True,
                        "root": os.path.relpath(root_dir, BASE_DIR),
                        "files": files,
                        "file_count": len(files),
                        "extension_stats": extension_stats,
                        "total_text_lines": total_lines,
                        "max_depth": max_depth,
                        "truncated": True
                    }

        return {
            "success": True,
            "root": os.path.relpath(root_dir, BASE_DIR),
            "files": files,
            "file_count": len(files),
            "extension_stats": extension_stats,
            "total_text_lines": total_lines,
            "max_depth": max_depth,
            "truncated": False
        }

    except Exception as e:
        return {
            "success": False,
            "error": f"生成项目概览失败：{str(e)}"
        }


def search_code(query: str, directory: str = ".", max_results: int = 30):
    try:
        if not is_safe_path(directory):
            return {
                "success": False,
                "error": "禁止访问项目目录外的路径"
            }

        root_dir = os.path.abspath(directory)
        max_results = int(max_results)
        results = []

        for current_dir, dirnames, filenames in os.walk(root_dir):
            dirnames[:] = [name for name in dirnames if not is_ignored_dir(name)]

            for filename in filenames:
                file_path = os.path.join(current_dir, filename)
                if not is_text_like_file(file_path):
                    continue

                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        for line_number, line in enumerate(f, start=1):
                            if query.lower() in line.lower():
                                results.append({
                                    "file_path": os.path.relpath(file_path, BASE_DIR),
                                    "line": line_number,
                                    "content": line.strip()
                                })

                            if len(results) >= max_results:
                                return {
                                    "success": True,
                                    "query": query,
                                    "results": results,
                                    "count": len(results),
                                    "truncated": True
                                }

                except UnicodeDecodeError:
                    continue

        return {
            "success": True,
            "query": query,
            "results": results,
            "count": len(results),
            "truncated": False
        }

    except Exception as e:
        return {
            "success": False,
            "error": f"搜索代码失败：{str(e)}"
        }


def inspect_python_file(file_path: str):
    try:
        if not is_safe_path(file_path):
            return {
                "success": False,
                "error": "禁止访问项目目录外的文件"
            }

        if not file_path.endswith(".py"):
            return {
                "success": False,
                "error": "目前只支持分析 Python 文件"
            }

        with open(file_path, "r", encoding="utf-8") as f:
            source = f.read()

        tree = ast.parse(source)
        imports = []
        classes = []
        functions = []

        for node in ast.iter_child_nodes(tree):
            if isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                imports.extend(f"{module}.{alias.name}" for alias in node.names)
            elif isinstance(node, ast.ClassDef):
                classes.append({
                    "name": node.name,
                    "line": node.lineno,
                    "methods": [
                        item.name for item in node.body
                        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
                    ]
                })
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.append({
                    "name": node.name,
                    "line": node.lineno,
                    "async": isinstance(node, ast.AsyncFunctionDef)
                })

        return {
            "success": True,
            "file_path": file_path,
            "imports": imports,
            "classes": classes,
            "functions": functions
        }

    except Exception as e:
        return {
            "success": False,
            "error": f"分析 Python 文件失败：{str(e)}"
        }


def scan_project_tree(directory: str = ".", max_depth: int = 4, max_files: int = 200):
    return get_project_overview(
        directory=directory,
        max_files=max_files,
        max_depth=max_depth
    )


def read_key_project_files(directory: str = ".", max_chars_per_file: int = 3000):
    try:
        if not is_safe_path(directory):
            return {
                "success": False,
                "error": "禁止访问项目目录外的路径"
            }

        root_dir = os.path.abspath(directory)
        max_chars_per_file = int(max_chars_per_file)
        files = []

        for current_dir, dirnames, filenames in os.walk(root_dir):
            dirnames[:] = [name for name in dirnames if not is_ignored_dir(name)]

            for filename in filenames:
                if filename not in KEY_PROJECT_FILES:
                    continue

                file_path = os.path.join(current_dir, filename)
                rel_path = os.path.relpath(file_path, BASE_DIR)
                file_result = read_file(rel_path, max_chars=max_chars_per_file)
                files.append({
                    "file_path": rel_path,
                    "content": file_result.get("content"),
                    "success": file_result.get("success"),
                    "truncated": file_result.get("truncated", False),
                    "error": file_result.get("error")
                })

        return {
            "success": True,
            "root": os.path.relpath(root_dir, BASE_DIR),
            "files": files,
            "count": len(files)
        }

    except Exception as e:
        return {
            "success": False,
            "error": f"读取关键项目文件失败：{str(e)}"
        }


def analyze_project(directory: str = ".", max_depth: int = 4):
    overview = scan_project_tree(directory=directory, max_depth=max_depth)
    key_files = read_key_project_files(directory=directory)

    return {
        "success": overview.get("success") and key_files.get("success"),
        "overview": overview,
        "key_files": key_files,
        "suggested_report_sections": [
            "项目整体功能",
            "技术栈判断",
            "主要模块职责",
            "当前项目优点",
            "当前项目不足",
            "下一步优化建议",
            "面试介绍方式"
        ]
    }


def build_rag_database(file_path: str):
    try:
        if not is_safe_path(file_path):
            return {
                "success": False,
                "error": "禁止读取项目目录外的文件"
            }

        result = build_vector_db(file_path)

        return {
            "success": True,
            "message": "RAG 向量数据库构建成功",
            "details": result
        }

    except Exception as e:
        return {
            "success": False,
            "error": f"构建 RAG 向量数据库失败：{str(e)}"
        }


def search_rag_docs(query: str, top_k: int = 3):
    try:
        top_k = int(top_k)
        docs = search_docs(query, top_k=top_k)

        return {
            "success": True,
            "query": query,
            "docs": docs,
            "count": len(docs)
        }

    except Exception as e:
        return {
            "success": False,
            "error": f"检索 RAG 文档失败：{str(e)}"
        }


def search_pdf_knowledge(query: str, k: int = 3):
    return search_rag_docs(query=query, top_k=k)


def clear_rag_database():
    try:
        if os.path.exists(DB_DIR):
            shutil.rmtree(DB_DIR)

        return {
            "success": True,
            "message": "RAG 向量数据库已清空"
        }

    except Exception as e:
        return {
            "success": False,
            "error": f"清空 RAG 向量数据库失败：{str(e)}"
        }


TOOLS = {
    "get_current_time": get_current_time,
    "calculate": calculate,
    "list_files": list_files,
    "read_file": read_file,
    "get_project_overview": get_project_overview,
    "search_code": search_code,
    "inspect_python_file": inspect_python_file,
    "scan_project_tree": scan_project_tree,
    "read_key_project_files": read_key_project_files,
    "analyze_project": analyze_project,
    "build_rag_database": build_rag_database,
    "search_rag_docs": search_rag_docs,
    "search_pdf_knowledge": search_pdf_knowledge,
    "clear_rag_database": clear_rag_database,
}


TOOL_SCHEMAS = {
    "get_current_time": {
        "description": "获取当前系统时间",
        "parameters": {}
    },
    "calculate": {
        "description": "计算简单数学表达式",
        "parameters": {
            "expression": "数学表达式，例如 123 * 456"
        }
    },
    "list_files": {
        "description": "列出指定目录下的文件和文件夹",
        "parameters": {
            "directory": "目录路径，例如 ./docs"
        }
    },
    "read_file": {
        "description": "读取指定文本文件内容",
        "parameters": {
            "file_path": "文件路径，例如 ./main.py",
            "max_chars": "最多读取字符数，默认 5000"
        }
    },
    "get_project_overview": {
        "description": "生成代码项目概览，包括文件列表、扩展名统计和文本代码行数",
        "parameters": {
            "directory": "项目目录，默认当前项目根目录 .",
            "max_files": "最多返回文件数量，默认 200",
            "max_depth": "最大扫描深度，默认 5"
        }
    },
    "search_code": {
        "description": "在项目代码文件中按关键词搜索，返回文件路径、行号和命中的代码行",
        "parameters": {
            "query": "要搜索的关键词，例如 FastAPI、agent_chat_v2、TODO",
            "directory": "搜索目录，默认当前项目根目录 .",
            "max_results": "最多返回结果数量，默认 30"
        }
    },
    "inspect_python_file": {
        "description": "解析 Python 文件的 import、class、function 结构，用于理解代码组织",
        "parameters": {
            "file_path": "Python 文件路径，例如 ./main.py"
        }
    },
    "scan_project_tree": {
        "description": "扫描项目目录树，过滤虚拟环境、缓存、构建产物和向量库目录",
        "parameters": {
            "directory": "项目目录，默认当前项目根目录 .",
            "max_depth": "最大扫描深度，默认 4",
            "max_files": "最多返回文件数量，默认 200"
        }
    },
    "read_key_project_files": {
        "description": "读取 README、requirements、主入口、配置文件等关键项目文件",
        "parameters": {
            "directory": "项目目录，默认当前项目根目录 .",
            "max_chars_per_file": "每个文件最多读取字符数，默认 3000"
        }
    },
    "analyze_project": {
        "description": "综合扫描项目结构和关键文件，用于生成项目分析报告",
        "parameters": {
            "directory": "项目目录，默认当前项目根目录 .",
            "max_depth": "最大扫描深度，默认 4"
        }
    },
    "build_rag_database": {
        "description": "读取项目目录内的 PDF 或 TXT 文件，并构建 RAG 向量数据库",
        "parameters": {
            "file_path": "文件路径，例如 ./docs/test.txt 或 ./uploads/example.pdf"
        }
    },
    "search_rag_docs": {
        "description": "从已经构建好的 RAG 向量数据库中检索与问题相关的文档片段",
        "parameters": {
            "query": "要检索的问题或关键词",
            "top_k": "返回片段数量，默认 3"
        }
    },
    "search_pdf_knowledge": {
        "description": "从 PDF/TXT 知识库中检索相关内容，适合回答文档问题",
        "parameters": {
            "query": "用户关于 PDF 或文档知识库的问题",
            "k": "返回片段数量，默认 3"
        }
    },
    "clear_rag_database": {
        "description": "清空当前 RAG 向量数据库",
        "parameters": {}
    }

}
