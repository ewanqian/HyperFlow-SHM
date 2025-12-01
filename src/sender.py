#!/usr/bin/env python3
"""
HyperFlow-SHM 发送端
"""

import argparse
import sys
from pipeline import GstWorker


class VideoSender:
    """视频发送类"""
    
    def __init__(self, socket_path="/tmp/videodata", source_type="test", 
                 width=1920, height=1080, framerate=30):
        """
        初始化视频发送端
        
        Args:
            socket_path: 共享内存 socket 路径
            source_type: 视频源类型 (test/camera/desktop)
            width: 视频宽度
            height: 视频高度
            framerate: 视频帧率
        """
        self.socket_path = socket_path
        self.source_type = source_type
        self.width = width
        self.height = height
        self.framerate = framerate
        self.gst_worker = None
        
    def _on_message_callback(self, message):
        """处理 GStreamer 消息"""
        msg_type = message.type
        if msg_type == Gst.MessageType.ERROR:
            err, debug = message.parse_error()
            print(f"Sender Error: {err}, Debug: {debug}")
    
    def get_pipeline_desc(self):
        """获取 GStreamer 管道描述字符串"""
        # 视频源配置
        if self.source_type == "test":
            source = f"videotestsrc pattern=ball"
        elif self.source_type == "camera":
            source = f"ksvideosrc"
        elif self.source_type == "desktop":
            source = f"dx9screencapsrc"
        else:
            source = f"videotestsrc pattern=ball"
        
        # 视频格式配置
        caps = f"video/x-raw,width={self.width},height={self.height},framerate={self.framerate}/1,format=I420"
        
        # 共享内存输出
        shmsink = f"shmsink socket-path={self.socket_path} wait-for-connection=false sync=true"
        
        # 完整管道描述
        pipeline_desc = f"{source} ! {caps} ! {shmsink}"
        
        return pipeline_desc
    
    def start(self):
        """启动发送端"""
        pipeline_desc = self.get_pipeline_desc()
        print(f"Starting sender with pipeline: {pipeline_desc}")
        
        self.gst_worker = GstWorker(pipeline_desc, self._on_message_callback)
        self.gst_worker.start()
    
    def stop(self):
        """停止发送端"""
        if self.gst_worker:
            self.gst_worker.stop()
    
    def is_running(self):
        """检查发送端是否正在运行"""
        if self.gst_worker:
            return self.gst_worker.is_running()
        return False


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="HyperPipe-SHM Video Sender")
    parser.add_argument("--socket-path", type=str, default="/tmp/videodata", 
                       help="Shared memory socket path")
    parser.add_argument("--source", type=str, choices=["test", "camera", "desktop"], 
                       default="test", help="Video source type")
    parser.add_argument("--width", type=int, default=1920, help="Video width")
    parser.add_argument("--height", type=int, default=1080, help="Video height")
    parser.add_argument("--framerate", type=int, default=30, help="Video framerate")
    
    args = parser.parse_args()
    
    # 创建并启动发送端
    sender = VideoSender(
        socket_path=args.socket_path,
        source_type=args.source,
        width=args.width,
        height=args.height,
        framerate=args.framerate
    )
    
    sender.start()
    
    # 保持运行
    try:
        print("Sender is running. Press Ctrl+C to stop.")
        while sender.is_running():
            import time
            time.sleep(1)
    except KeyboardInterrupt:
        print("Stopping sender...")
        sender.stop()
    except Exception as e:
        print(f"Unexpected error: {e}")
        sender.stop()


if __name__ == "__main__":
    sys.exit(main())