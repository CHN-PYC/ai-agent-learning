import os
from datetime import datetime


def get_current_time():
    now = datetime.now()
    return now.strftime("%Y-%m-%d %H:%M:%S")


def calculate(expression: str):
    try:
        # 学习阶段先这样写，后面会换成更安全的解析器
        result = eval(expression)
        return str(result)
    except Exception as e:
        return f"计算失败：{str(e)}"


def list_files(directory: str = "./docs"):
    try:
        if not os.path.exists(directory):
            return f"目录不存在：{directory}"

        files = os.listdir(directory)

        if not files:
            return f"目录为空：{directory}"

        return "\n".join(files)

    except Exception as e:
        return f"读取目录失败：{str(e)}"