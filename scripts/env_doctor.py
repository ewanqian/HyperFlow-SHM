#!/usr/bin/env python3
"""
环境诊断脚本 (Environment Doctor)
用于检测和修复 GStreamer 开发环境
"""

import os
import sys
import subprocess


def check_python_version():
    """检查 Python 版本"""
    print("=== 检查 Python 版本 ===")
    version = sys.version_info
    print(f"当前 Python 版本: {version.major}.{version.minor}.{version.micro}")
    
    if version.major == 3 and version.minor >= 8:
        print("✓ Python 版本符合要求 (>= 3.8)")
        return True
    else:
        print("✗ Python 版本过低，需要 3.8 或以上")
        return False


def check_gstreamer_core():
    """检查 GStreamer 核心库"""
    print("\n=== 检查 GStreamer 核心库 ===")
    
    # 检查系统环境变量 PATH 中是否包含 GStreamer
    path_env = os.environ.get('PATH', '')
    gstreamer_path_found = any('gstreamer\\1.0\\msvc_x86_64\\bin' in path for path in path_env.split(';'))
    
    if gstreamer_path_found:
        print("✓ GStreamer 核心库路径已在 PATH 中找到")
        return True
    else:
        print("✗ GStreamer 核心库路径未找到")
        print("  请确保 GStreamer 已安装，并且环境变量 PATH 中包含 gstreamer\\1.0\\msvc_x86_64\\bin")
        return False


def check_gstreamer_shm_plugin():
    """检查 GStreamer 共享内存插件"""
    print("\n=== 检查 GStreamer 共享内存插件 ===")
    
    try:
        # 运行 gst-inspect-1.0.exe shm 命令
        result = subprocess.run(['gst-inspect-1.0.exe', 'shm'], 
                              capture_output=True, text=True, timeout=5)
        
        if result.returncode == 0:
            print("✓ GStreamer 共享内存插件已安装")
            return True
        else:
            print("✗ GStreamer 共享内存插件未安装")
            print(f"  错误信息: {result.stderr}")
            return False
    except FileNotFoundError:
        print("✗ gst-inspect-1.0.exe 命令未找到")
        return False
    except subprocess.TimeoutExpired:
        print("✗ 命令执行超时")
        return False


def check_python_dependencies():
    """检查 Python 依赖"""
    print("\n=== 检查 Python 依赖 ===")
    
    try:
        import gi
        gi.require_version('Gst', '1.0')
        gi.require_version('GstVideo', '1.0')
        print("✓ PyGObject 和 GStreamer Python 绑定已安装")
        return True
    except ImportError as e:
        print(f"✗ PyGObject 或 GStreamer Python 绑定未安装: {e}")
        print("  建议安装命令:")
        print("  pip install PyGObject")
        print("  注意: 在 Windows 上，可能需要先安装 GTK 运行时")
        return False


def check_pyqt5():
    """检查 PyQt5"""
    print("\n=== 检查 PyQt5 ===")
    
    try:
        from PyQt5 import QtWidgets, QtGui, QtCore
        print("✓ PyQt5 已安装")
        return True
    except ImportError as e:
        print(f"✗ PyQt5 未安装: {e}")
        print("  建议安装命令:")
        print("  pip install PyQt5")
        return False


def main():
    """主函数"""
    print("=" * 50)
    print("HyperPipe-SHM 环境诊断工具")
    print("=" * 50)
    
    # 执行所有检查
    checks = [
        check_python_version,
        check_gstreamer_core,
        check_gstreamer_shm_plugin,
        check_python_dependencies,
        check_pyqt5
    ]
    
    results = []
    for check in checks:
        results.append(check())
    
    # 总结
    print("\n" + "=" * 50)
    print("诊断结果总结")
    print("=" * 50)
    
    if all(results):
        print("✓ 所有检查项均通过！环境已准备就绪")
        return 0
    else:
        failed_count = len([r for r in results if not r])
        print(f"✗ 共有 {failed_count} 项检查未通过")
        print("\n修复指南:")
        print("1. 安装 GStreamer MSVC 版本 (Windows):")
        print("   - Runtime 包: https://gstreamer.freedesktop.org/data/pkg/windows/1.22.7/mingw/gstreamer-1.0-msvc-x86_64-1.22.7.msi")
        print("   - Development 包: https://gstreamer.freedesktop.org/data/pkg/windows/1.22.7/mingw/gstreamer-1.0-devel-msvc-x86_64-1.22.7.msi")
        print("2. 安装 Python 依赖:")
        print("   pip install -r requirements.txt")
        return 1


if __name__ == "__main__":
    sys.exit(main())