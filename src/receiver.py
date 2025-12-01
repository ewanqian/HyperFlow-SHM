#!/usr/bin/env python3
"""
HyperPipe-SHM 接收端 (GUI)
"""

import sys
import gi
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QLineEdit, QLabel, 
                             QStatusBar)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont

# 设置 GStreamer 版本
gi.require_version('Gst', '1.0')
gi.require_version('GstVideo', '1.0')

from gi.repository import Gst, GstVideo, GObject

from pipeline import GstWorker

# 初始化 GStreamer
Gst.init(None)


class VideoWidget(QWidget):
    """视频显示组件"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background-color: black;")
        self.video_sink = None
        
    def setup_video_sink(self, pipeline):
        """设置视频 sink 并将其连接到窗口"""
        # 获取 video sink 元素
        self.video_sink = pipeline.get_by_name("video_sink")
        if not self.video_sink:
            print("Error: video_sink not found in pipeline")
            return False
        
        # 设置窗口句柄
        def set_window_handle(bus, message):
            if message.type == Gst.MessageType.ELEMENT:
                if GstVideo.is_video_overlay_prepare_window_handle_message(message):
                    # 在 Windows 上，使用 winId() 获取窗口句柄
                    window_handle = self.winId()
                    GstVideo.video_overlay_set_window_handle(self.video_sink, window_handle)
            return True
        
        # 添加消息监听器
        bus = pipeline.get_bus()
        bus.add_signal_watch()
        bus.connect("message", set_window_handle)
        
        return True


class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("HyperPipe-SHM Receiver")
        self.setGeometry(100, 100, 1024, 768)
        
        # 初始化 GStreamer 工作器
        self.gst_worker = None
        
        # 创建 UI
        self._create_ui()
        
        # 创建定时器，用于更新状态
        self.status_timer = QTimer(self)
        self.status_timer.timeout.connect(self._update_status)
        self.status_timer.start(1000)
    
    def _create_ui(self):
        """创建用户界面"""
        # 主布局
        central_widget = QWidget()
        main_layout = QVBoxLayout(central_widget)
        
        # 控制面板
        control_layout = QHBoxLayout()
        
        # Socket Path 输入
        socket_label = QLabel("Socket Path:")
        socket_label.setFont(QFont("Arial", 10))
        control_layout.addWidget(socket_label)
        
        self.socket_edit = QLineEdit()
        self.socket_edit.setText("/tmp/videodata")
        self.socket_edit.setFont(QFont("Arial", 10))
        control_layout.addWidget(self.socket_edit, 1)
        
        # 连接按钮
        self.connect_btn = QPushButton("Connect")
        self.connect_btn.setFont(QFont("Arial", 10))
        self.connect_btn.clicked.connect(self._on_connect_clicked)
        control_layout.addWidget(self.connect_btn)
        
        # 断开按钮
        self.disconnect_btn = QPushButton("Disconnect")
        self.disconnect_btn.setFont(QFont("Arial", 10))
        self.disconnect_btn.clicked.connect(self._on_disconnect_clicked)
        self.disconnect_btn.setEnabled(False)
        control_layout.addWidget(self.disconnect_btn)
        
        main_layout.addLayout(control_layout)
        
        # 视频显示区域
        self.video_widget = VideoWidget()
        main_layout.addWidget(self.video_widget, 1)
        
        # 状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Disconnected")
        
        self.setCentralWidget(central_widget)
    
    def _get_pipeline_desc(self):
        """获取 GStreamer 管道描述字符串"""
        socket_path = self.socket_edit.text()
        
        # 共享内存输入 -> 视频格式转换 -> 视频输出
        pipeline_desc = (
            f"shmsrc socket-path={socket_path} ! "
            f"video/x-raw,format=I420 ! "
            f"videoconvert ! "
            f"autovideosink name=video_sink"
        )
        
        return pipeline_desc
    
    def _on_message_callback(self, message):
        """处理 GStreamer 消息"""
        msg_type = message.type
        if msg_type == Gst.MessageType.ERROR:
            err, debug = message.parse_error()
            self.status_bar.showMessage(f"Error: {err}")
            print(f"Receiver Error: {err}, Debug: {debug}")
        elif msg_type == Gst.MessageType.STATE_CHANGED:
            if message.src == self.gst_worker.pipeline:
                old_state, new_state, pending_state = message.parse_state_changed()
                if new_state == Gst.State.PLAYING:
                    self.status_bar.showMessage("Connected and playing")
    
    def _on_connect_clicked(self):
        """连接按钮点击事件"""
        if self.gst_worker and self.gst_worker.is_running():
            self.status_bar.showMessage("Already connected")
            return
        
        # 获取管道描述
        pipeline_desc = self._get_pipeline_desc()
        print(f"Connecting with pipeline: {pipeline_desc}")
        
        # 创建并启动 GStreamer 工作器
        self.gst_worker = GstWorker(pipeline_desc, self._on_message_callback)
        self.gst_worker.start()
        
        # 设置视频窗口
        if self.gst_worker.pipeline:
            self.video_widget.setup_video_sink(self.gst_worker.pipeline)
        
        # 更新 UI 状态
        self.connect_btn.setEnabled(False)
        self.disconnect_btn.setEnabled(True)
        self.socket_edit.setEnabled(False)
        self.status_bar.showMessage("Connecting...")
    
    def _on_disconnect_clicked(self):
        """断开按钮点击事件"""
        if self.gst_worker:
            self.gst_worker.stop()
            self.gst_worker = None
        
        # 更新 UI 状态
        self.connect_btn.setEnabled(True)
        self.disconnect_btn.setEnabled(False)
        self.socket_edit.setEnabled(True)
        self.status_bar.showMessage("Disconnected")
    
    def _update_status(self):
        """更新状态"""
        if self.gst_worker and self.gst_worker.is_running():
            self.status_bar.showMessage("Connected and playing")
        else:
            self.status_bar.showMessage("Disconnected")
    
    def closeEvent(self, event):
        """窗口关闭事件"""
        if self.gst_worker:
            self.gst_worker.stop()
        event.accept()


def main():
    """主函数"""
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()