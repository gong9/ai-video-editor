# API 文档

## 概述

AI Video Editor API 提供视频上传、转写、AI 剪辑和导出功能。

Base URL: `http://localhost:8000/api/v1`

## 端点

### 上传视频

```
POST /upload
Content-Type: multipart/form-data
```

**请求参数**
- `file`: 视频文件 (MP4, WebM, MOV)

**响应**
```json
{
  "video_id": "vid_abc123",
  "filename": "my_video.mp4",
  "size": 10485760,
  "duration": 120.5,
  "message": "Upload successful"
}
```

### 语音转文字

```
POST /transcribe
Content-Type: application/json
```

**请求**
```json
{
  "video_id": "vid_abc123"
}
```

**响应**
```json
{
  "video_id": "vid_abc123",
  "segments": [
    {"start": "00:00:00", "end": "00:00:05", "text": "大家好"},
    {"start": "00:00:05", "end": "00:00:10", "text": "今天我们来讨论"}
  ],
  "full_text": "大家好，今天我们来讨论...",
  "language": "zh",
  "duration": 120.5
}
```

### AI 剪辑

```
POST /ai/cut
Content-Type: application/json
```

**请求**
```json
{
  "video_id": "vid_abc123",
  "target_duration": "3min",
  "style": "highlights",
  "instructions": "保留产品介绍部分"
}
```

**响应**
```json
{
  "video_id": "vid_abc123",
  "cuts": [
    {"start": "00:01:23", "end": "00:02:45", "reason": "核心观点", "score": 0.95},
    {"start": "00:05:10", "end": "00:06:30", "reason": "精彩案例", "score": 0.85}
  ],
  "estimated_duration": "3:12",
  "original_duration": "30:00",
  "compression_ratio": 0.1
}
```

### 导出视频

```
POST /export
Content-Type: application/json
```

**请求**
```json
{
  "video_id": "vid_abc123",
  "cuts": [...],
  "format": "mp4",
  "quality": "medium"
}
```

**响应**
```json
{
  "job_id": "job_xyz789",
  "message": "Export job created"
}
```

### 查询导出状态

```
GET /export/{job_id}
```

**响应**
```json
{
  "job_id": "job_xyz789",
  "status": "completed",
  "progress": 100,
  "url": "/exports/job_xyz789.mp4"
}
```

