#!/usr/bin/env python3
"""
GStreamer 管道封装类
"""

import gi
import threading
import time

# 设置 GStreamer 版本
gi.require_version('Gst', '1.0')
gi.require_version('GstVideo', '1.0')

from gi.repository import Gst, GObject, GLib

# 初始化 GStreamer
Gst.init(None)


class GstWorker:
    """GStreamer 管道工作类"""
    
    def __init__(self, pipeline_desc, on_message_callback=None):
        """
        初始化 GstWorker
        
        Args:
            pipeline_desc: GStreamer 管道描述字符串
            on_message_callback: 消息回调函数，用于处理管道事件
        """
        self.pipeline_desc = pipeline_desc
        self.pipeline = None
        self.bus = None
        self.loop = None
        self.thread = None
        self.running = False
        self.on_message_callback = on_message_callback
        self.reconnect_timer = None
        self.reconnect_interval = 5  # 重连间隔（秒）
        
    def _on_bus_message(self, bus, message):
        """处理管道总线消息"""
        msg_type = message.type
        
        if self.on_message_callback:
            self.on_message_callback(message)
        
        if msg_type == Gst.MessageType.EOS:
            print("Received EOS message")
            self.stop()
        elif msg_type == Gst.MessageType.ERROR:
            err, debug = message.parse_error()
            print(f"Error: {err}, Debug: {debug}")
            self.stop()
            # 自动重连
            self._schedule_reconnect()
        elif msg_type == Gst.MessageType.WARNING:
            warn, debug = message.parse_warning()
            print(f"Warning: {warn}, Debug: {debug}")
        elif msg_type == Gst.MessageType.STATE_CHANGED:
            if message.src == self.pipeline:
                old_state, new_state, pending_state = message.parse_state_changed()
                print(f"Pipeline state changed: {old_state} -> {new_state} -> {pending_state}")
        
        return True
    
    def _schedule_reconnect(self):
        """安排自动重连"""
        if self.reconnect_timer is None:
            print(f"Scheduling reconnect in {self.reconnect_interval} seconds")
            self.reconnect_timer = threading.Timer(self.reconnect_interval, self.start)
            self.reconnect_timer.daemon = True
            self.reconnect_timer.start()
    
    def _run_loop(self):
        """运行 GLib 事件循环"""
        self.loop = GLib.MainLoop()
        try:
            self.loop.run()
        except KeyboardInterrupt:
            self.stop()
    
    def start(self):
        """启动 GStreamer 管道"""
        if self.running:
            print("Pipeline is already running")
            return
        
        # 取消之前的重连定时器
        if self.reconnect_timer:
            self.reconnect_timer.cancel()
            self.reconnect_timer = None
        
        print(f"Creating pipeline: {self.pipeline_desc}")
        
        # 创建管道
        self.pipeline = Gst.parse_launch(self.pipeline_desc)
        
        if not self.pipeline:
            print("Failed to create pipeline")
            return
        
        # 获取总线并添加消息监听器
        self.bus = self.pipeline.get_bus()
        self.bus.add_signal_watch()
        self.bus.connect("message", self._on_bus_message)
        
        # 设置管道状态为播放
        ret = self.pipeline.set_state(Gst.State.PLAYING)
        if ret == Gst.StateChangeReturn.FAILURE:
            print("Failed to set pipeline to PLAYING state")
            self.pipeline = None
            return
        
        self.running = True
        
        # 启动事件循环线程
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()
        
        print("Pipeline started successfully")
    
    def stop(self):
        """停止 GStreamer 管道"""
        if not self.running:
            print("Pipeline is not running")
            return
        
        self.running = False
        
        # 停止事件循环
        if self.loop:
            self.loop.quit()
        
        # 等待事件循环线程结束
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2.0)
        
        # 设置管道状态为 NULL
        if self.pipeline:
            self.pipeline.set_state(Gst.State.NULL)
        
        # 移除总线监听器
        if self.bus:
            self.bus.remove_signal_watch()
        
        # 清理资源
        self.pipeline = None
        self.bus = None
        self.loop = None
        self.thread = None
        
        print("Pipeline stopped")
    
    def is_running(self):
        """检查管道是否正在运行"""
        return self.running
    
    def set_pipeline_desc(self, pipeline_desc):
        """设置新的管道描述字符串"""
        self.pipeline_desc = pipeline_desc
        # 如果管道正在运行，先停止再重新启动
        if self.running:
            self.stop()
            time.sleep(0.1)
            self.start()
