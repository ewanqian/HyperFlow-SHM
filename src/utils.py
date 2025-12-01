#!/usr/bin/env python3
"""
工具类
"""

import os
import platform


def is_windows():
    """检查是否为 Windows 系统"""
    return platform.system() == "Windows"


def get_default_socket_path():
    """获取默认的 socket 路径"""
    if is_windows():
        # 在 Windows 上，使用命名管道路径
        return "\\\\.\\pipe\\hyperpipe-shm"
    else:
        # 在 Linux/macOS 上，使用文件系统路径
        return "/tmp/hyperpipe-shm"


def validate_socket_path(path):
    """验证 socket 路径是否有效"""
    if not path:
        return False, "Socket path cannot be empty"
    
    if is_windows():
        # Windows 命名管道路径格式检查
        if not path.startswith("\\\\.\\pipe\\"):
            return False, "Windows socket path must start with \\\\.\\pipe\\"
    else:
        # Linux/macOS 文件系统路径检查
        if not os.path.isabs(path):
            return False, "Linux/macOS socket path must be an absolute path"
    
    return True, ""


def format_video_size(width, height):
    """格式化视频尺寸为字符串"""
    return f"{width}x{height}"


def parse_video_size(size_str):
    """解析视频尺寸字符串"""
    try:
        width, height = map(int, size_str.split("x"))
        return width, height
    except ValueError:
        return None, None
