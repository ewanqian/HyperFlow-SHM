# HyperFlow-SHM 架构设计文档

## 项目概述
HyperFlow-SHM 是一个基于 GStreamer 和共享内存（Shared Memory）技术的高性能视频传输工具，旨在解决 NDI 在本地传输时的延迟与卡顿问题。

## 核心原理

### 为什么 NDI 会卡顿？
- **网络协议栈开销**：NDI 使用网络协议进行传输，涉及 TCP/IP 协议栈的处理，增加了延迟
- **编解码延迟**：NDI 通常需要进行视频编解码，进一步增加了处理时间
- **带宽限制**：即使在本地网络，网络带宽也可能成为瓶颈

### Shared Memory (SHM) 的优势
Shared Memory 技术实现了**零拷贝**数据传输：
- 将 RAM 伪装成 socket 文件路径（如 `/tmp/videodata`）
- 发送方直接将数据写入共享内存区域
- 接收方直接从共享内存区域读取数据
- 避免了传统网络传输中的多次数据拷贝
- 实现进程间纳秒级传输

## GStreamer 架构图

### 发送端 Pipeline
```
Source -> Caps -> ShmSink
```

### 接收端 Pipeline
```
ShmSrc -> Caps -> VideoConvert -> AutoVideoSink (GUI)
```

### Mermaid 架构图
```mermaid
flowchart TD
    subgraph 发送端
        S[Source<br/>videotestsrc/dx9screencapsrc] --> C[Caps<br/>视频格式定义]
        C --> SS[ShmSink<br/>共享内存输出]
        SS --> SHM[共享内存区域<br/>/tmp/videodata]
    end
    
    subgraph 接收端
        SHM --> SR[ShmSrc<br/>共享内存输入]
        SR --> C2[Caps<br/>视频格式匹配]
        C2 --> VC[VideoConvert<br/>格式转换]
        VC --> VS[AutoVideoSink<br/>视频显示]
    end
```

## 技术栈

- **Language**: Python 3.8+
- **GUI Framework**: PyQt5 (高性能，易于嵌入视频窗口)
- **Core Library**: GStreamer 1.22+ (MSVC版)
- **Binding**: PyGObject (Python 的 GStreamer 绑定)

## 项目结构

```
HyperFlow-SHM/
├── src/
│   ├── sender.py       # 模拟发送端 (Headless)
│   ├── receiver.py     # GUI 接收端
│   ├── pipeline.py     # GStreamer 管道封装类 (核心逻辑)
│   └── utils.py        # 工具类
├── scripts/
│   └── env_doctor.py   # 环境诊断脚本
├── requirements.txt    # Python 依赖
├── README.md           # 项目说明文档
├── ARCH_DESIGN.md      # 架构设计文档
└── AUDIO_SUPPORT.md    # 音频支持说明
```

## 核心组件设计

### 1. GstWorker 类
- 封装 GStreamer 管道的创建、启动、停止和错误处理
- 提供信号机制，用于处理管道事件
- 支持自动重连功能

### 2. 发送端 (sender.py)
- 默认使用 videotestsrc 生成测试视频
- 支持接入本地摄像头或桌面捕获 (dx9screencapsrc)
- 可配置视频分辨率、帧率和格式

### 3. 接收端 (receiver.py)
- 使用 PyQt5 构建 GUI 界面
- 支持输入管道名称（Socket Path）
- 支持动态连接和断开
- 将 GStreamer 画面渲染到 Qt 窗口中

## 性能优化

1. **零拷贝传输**：使用共享内存技术避免数据拷贝
2. **直接渲染**：将视频画面直接渲染到 Qt 窗口，减少上下文切换
3. **高效的管道管理**：使用 GStreamer 的高效管道处理
4. **优化的视频格式**：支持 I420/RGBA 无损传输

## 兼容性考虑

- **Windows 平台**：使用 MSVC 版本的 GStreamer
- **Python 版本**：兼容 Python 3.8 及以上
- **GStreamer 版本**：兼容 GStreamer 1.22 及以上

## 未来扩展

1. 支持 Spout/Syphon 桥接
2. 支持音频同步传输
3. 支持多通道传输
4. 提供更丰富的配置选项
5. 支持跨平台（Linux/macOS）