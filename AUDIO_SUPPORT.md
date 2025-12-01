# 音频支持说明

## 当前状态
目前 HyperFlow-SHM 仅实现了视频流的共享内存传输，**不支持音频传输**。

## 技术分析

### 为什么当前版本没有音频？
1. **设计重点**：初始设计专注于实现低延迟视频传输，优先保证视频功能的稳定性
2. **复杂度考虑**：音频处理需要额外的编解码和同步机制，增加了系统复杂度
3. **资源优化**：某些场景下可能只需要视频传输，避免不必要的资源消耗

### 如何扩展音频支持？

#### 1. 修改发送端 (sender.py)
需要在 GStreamer 管道中添加音频源和音频处理组件：
```python
# 示例：添加音频支持的发送端管道
audio_source = "audiotestsrc"  # 或 wasapisrc (Windows) / pulsesrc (Linux)
audio_caps = "audio/x-raw,format=S16LE,channels=2,rate=48000"
audio_shmsink = f"shmsink socket-path={self.audio_socket_path} wait-for-connection=false"

# 完整管道：视频 + 音频 (使用 tee 和 queue 分支)
pipeline_desc = (
    f"videotestsrc ! video/x-raw,width=1920,height=1080,framerate=30/1 ! tee name=vtee "
    f"audiotestsrc ! audio/x-raw,channels=2,rate=48000 ! tee name=atee "
    f"vtee. ! queue ! shmsink socket-path={self.video_socket_path} "
    f"atee. ! queue ! shmsink socket-path={self.audio_socket_path} "
)
```

#### 2. 修改接收端 (receiver.py)
需要添加音频接收和播放组件：
```python
# 示例：添加音频支持的接收端管道
pipeline_desc = (
    f"shmsrc socket-path={self.video_socket_path} ! video/x-raw ! videoconvert ! autovideosink "
    f"shmsrc socket-path={self.audio_socket_path} ! audio/x-raw ! audioconvert ! autoaudiosink "
)
```

#### 3. 关键技术点
- **同步机制**：需要确保音视频同步，避免唇音不同步问题
- **共享内存管理**：音频需要独立的共享内存区域
- **格式协商**：音视频格式需要匹配，避免编解码错误
- **资源管理**：音频流会增加 CPU 和内存消耗

## 实现建议

如果需要添加音频支持，建议分阶段实现：

1. **基础音频传输**：实现简单的音频流共享内存传输
2. **音视频同步**：添加 PTS (Presentation Time Stamp) 同步机制
3. **多格式支持**：支持多种音频格式 (PCM, AAC, etc.)
4. **动态配置**：允许用户选择是否启用音频传输

## 性能影响

添加音频支持会对系统性能产生一定影响：
- CPU 使用率：增加约 5-15% (取决于音频格式和采样率)
- 内存占用：增加约 10-50MB (取决于音频缓冲区大小)
- 延迟：音频处理可能增加 1-5ms 延迟

## 结论

当前版本的 HyperFlow-SHM 确实只支持视频传输，不包含音频功能。但从技术角度看，完全可以通过扩展 GStreamer 管道来添加音频支持，实现完整的音视频流传输。