"""Chinese user-facing error messages."""
import json

import requests


def friendly_error(exc: Exception, context: str) -> str:
    """Convert common technical exceptions into Chinese log messages."""
    if isinstance(exc, requests.exceptions.Timeout):
        reason = "网络请求超时"
    elif isinstance(exc, requests.exceptions.SSLError):
        reason = "安全连接失败，请检查网络环境或系统时间"
    elif isinstance(exc, requests.exceptions.ConnectionError):
        reason = "无法连接服务器，请检查网络连接"
    elif isinstance(exc, json.JSONDecodeError):
        reason = "服务器返回的数据格式异常"
    elif isinstance(exc, PermissionError):
        reason = "没有文件读写权限"
    elif isinstance(exc, FileNotFoundError):
        reason = "找不到指定的文件"
    elif isinstance(exc, (ValueError, KeyError, TypeError)):
        reason = "服务器返回内容格式异常"
    else:
        reason = "程序内部发生异常"

    return f"{context}：{reason}。详细信息已写入运行日志"
