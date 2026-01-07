#!/usr/bin/env python3
"""测试 Whisper API 调用，排查崩溃问题."""

import os
import sys
from pathlib import Path

# 设置环境
os.chdir(Path(__file__).parent)
sys.path.insert(0, "src")

print("=" * 50)
print("🔍 开始排查 Whisper API 崩溃问题")
print("=" * 50)

# 1. 检查 Python 版本
print(f"\n📌 Python 版本: {sys.version}")

# 2. 检查环境变量
from dotenv import load_dotenv
load_dotenv()

api_key = os.getenv("OPENAI_API_KEY", "")
api_base = os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1")
print(f"📌 API Base: {api_base}")
print(f"📌 API Key: {api_key[:10]}...{api_key[-4:]}")

# 3. 找一个测试视频
uploads_dir = Path("uploads")
if not uploads_dir.exists():
    print("❌ uploads 目录不存在")
    sys.exit(1)

videos = list(uploads_dir.glob("*.mp4"))
if not videos:
    print("❌ 没有找到测试视频，请先上传一个视频")
    sys.exit(1)

test_video = videos[0]
file_size_mb = test_video.stat().st_size / (1024 * 1024)
print(f"📌 测试文件: {test_video}")
print(f"📌 文件大小: {file_size_mb:.2f} MB")

# 4. 测试 requests 是否能正常工作
print("\n" + "=" * 50)
print("🧪 测试 1: requests 基本功能")
print("=" * 50)

try:
    import requests
    print("✅ requests 导入成功")
    
    # 简单 GET 请求测试
    r = requests.get("https://httpbin.org/get", timeout=10)
    print(f"✅ HTTP GET 测试成功: {r.status_code}")
except Exception as e:
    print(f"❌ requests 测试失败: {e}")

# 5. 测试文件读取
print("\n" + "=" * 50)
print("🧪 测试 2: 大文件读取")
print("=" * 50)

try:
    with open(test_video, "rb") as f:
        # 只读取前 1MB
        data = f.read(1024 * 1024)
        print(f"✅ 文件读取成功: 读取了 {len(data)} 字节")
except Exception as e:
    print(f"❌ 文件读取失败: {e}")

# 6. 测试 multipart 上传（不实际发送）
print("\n" + "=" * 50)
print("🧪 测试 3: 准备 multipart 数据")
print("=" * 50)

try:
    with open(test_video, "rb") as f:
        files = {
            "file": (test_video.name, f, "audio/mp4"),
        }
        data = {
            "model": "whisper-1",
            "response_format": "verbose_json",
            "language": "zh",
        }
        print(f"✅ multipart 数据准备成功")
except Exception as e:
    print(f"❌ multipart 准备失败: {e}")

# 7. 实际调用 Whisper API
print("\n" + "=" * 50)
print("🧪 测试 4: 调用 Whisper API")
print("=" * 50)

url = f"{api_base}/audio/transcriptions"
print(f"📤 URL: {url}")

try:
    headers = {
        "Authorization": f"Bearer {api_key}",
    }
    
    with open(test_video, "rb") as f:
        files = {
            "file": (test_video.name, f, "audio/mp4"),
        }
        data = {
            "model": "whisper-1",
            "response_format": "verbose_json",
            "language": "zh",
        }
        
        print("📤 开始上传...")
        response = requests.post(
            url,
            headers=headers,
            files=files,
            data=data,
            timeout=600,
        )
    
    print(f"📥 响应状态码: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"✅ 转录成功!")
        print(f"   片段数: {len(result.get('segments', []))}")
        print(f"   文本: {result.get('text', '')[:100]}...")
    else:
        print(f"❌ API 错误: {response.text}")

except Exception as e:
    print(f"❌ API 调用失败: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 50)
print("🏁 测试完成")
print("=" * 50)

