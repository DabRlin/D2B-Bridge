# -*- coding: utf-8 -*-
"""
文件上传功能测试
"""
import requests
import json
import os
import tempfile

PROXY_URL = "http://localhost:8000"


def test_upload_file():
    """测试文件上传"""
    print("\n" + "="*60)
    print("测试: 文件上传")
    print("="*60)
    
    # 创建临时测试文件
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
        f.write("# 项目需求文档\n\n")
        f.write("## 1. 项目背景\n")
        f.write("本项目旨在开发一个 Dify 到 Bisheng 的 API 中转服务。\n\n")
        f.write("## 2. 功能需求\n")
        f.write("- 支持对话消息转发\n")
        f.write("- 支持流式响应\n")
        f.write("- 支持文件上传\n")
        f.write("- 支持多轮对话\n\n")
        f.write("## 3. 技术栈\n")
        f.write("- Python 3.10+\n")
        f.write("- Flask\n")
        f.write("- Requests\n")
        temp_file_path = f.name
    
    try:
        # 上传文件
        with open(temp_file_path, 'rb') as f:
            files = {'file': ('test_document.txt', f, 'text/plain')}
            data = {'user': 'test_user'}
            
            response = requests.post(
                f"{PROXY_URL}/v1/files/upload",
                files=files,
                data=data
            )
        
        print(f"状态码: {response.status_code}")
        print(f"响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
        
        if response.status_code == 201:
            result = response.json()
            print(f"\n✅ 文件上传成功")
            print(f"   - ID: {result.get('id')}")
            print(f"   - 文件名: {result.get('name')}")
            print(f"   - 大小: {result.get('size')} bytes")
            return result.get('id')
        else:
            print(f"\n❌ 文件上传失败")
            return None
            
    finally:
        # 清理临时文件
        os.unlink(temp_file_path)


def test_upload_image():
    """测试图片上传"""
    print("\n" + "="*60)
    print("测试: 图片上传")
    print("="*60)
    
    # 创建一个简单的 PNG 图片（1x1 像素）
    # PNG 文件头 + IHDR + IDAT + IEND
    png_data = bytes([
        0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A,  # PNG signature
        0x00, 0x00, 0x00, 0x0D, 0x49, 0x48, 0x44, 0x52,  # IHDR chunk
        0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x01,
        0x08, 0x02, 0x00, 0x00, 0x00, 0x90, 0x77, 0x53,
        0xDE, 0x00, 0x00, 0x00, 0x0C, 0x49, 0x44, 0x41,  # IDAT chunk
        0x54, 0x08, 0xD7, 0x63, 0xF8, 0xFF, 0xFF, 0x3F,
        0x00, 0x05, 0xFE, 0x02, 0xFE, 0xDC, 0xCC, 0x59,
        0xE7, 0x00, 0x00, 0x00, 0x00, 0x49, 0x45, 0x4E,  # IEND chunk
        0x44, 0xAE, 0x42, 0x60, 0x82
    ])
    
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
        f.write(png_data)
        temp_file_path = f.name
    
    try:
        with open(temp_file_path, 'rb') as f:
            files = {'file': ('test_image.png', f, 'image/png')}
            data = {'user': 'test_user'}
            
            response = requests.post(
                f"{PROXY_URL}/v1/files/upload",
                files=files,
                data=data
            )
        
        print(f"状态码: {response.status_code}")
        print(f"响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
        
        if response.status_code == 201:
            result = response.json()
            print(f"\n✅ 图片上传成功")
            print(f"   - ID: {result.get('id')}")
            print(f"   - MIME: {result.get('mime_type')}")
            return result.get('id')
        else:
            print(f"\n❌ 图片上传失败")
            return None
            
    finally:
        os.unlink(temp_file_path)


def test_chat_with_file(upload_file_id: str):
    """测试带文件的对话"""
    print("\n" + "="*60)
    print("测试: 带文件的对话")
    print("="*60)
    
    if not upload_file_id:
        print("❌ 没有可用的文件 ID")
        return
    
    response = requests.post(
        f"{PROXY_URL}/v1/chat-messages",
        json={
            "query": "请分析这个文件的内容",
            "user": "test_user",
            "response_mode": "streaming",
            "files": [
                {
                    "type": "document",
                    "transfer_method": "local_file",
                    "upload_file_id": upload_file_id
                }
            ]
        },
        stream=True
    )
    
    print(f"状态码: {response.status_code}")
    
    if response.status_code == 200:
        print("\n流式响应:")
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data:'):
                    data_str = line_str[5:].strip()
                    if data_str:
                        try:
                            event = json.loads(data_str)
                            event_type = event.get('event', '')
                            if event_type == 'message':
                                answer = event.get('answer', '')
                                print(f"  [message] {answer[:100]}..." if len(answer) > 100 else f"  [message] {answer}")
                            elif event_type == 'message_end':
                                print("  [message_end]")
                                break
                            elif event_type == 'workflow_started':
                                print("  [workflow_started]")
                            elif event_type == 'error':
                                print(f"  [error] {event.get('message', '')}")
                                break
                        except:
                            pass
        print("\n✅ 带文件的对话完成")
    else:
        print(f"❌ 请求失败: {response.text}")


def test_chat_with_remote_url():
    """测试带远程 URL 的对话"""
    print("\n" + "="*60)
    print("测试: 带远程 URL 的对话")
    print("="*60)
    
    # 使用一个公开的图片 URL
    image_url = "https://www.python.org/static/community_logos/python-logo.png"
    
    response = requests.post(
        f"{PROXY_URL}/v1/chat-messages",
        json={
            "query": "请描述这张图片",
            "user": "test_user",
            "response_mode": "blocking",
            "files": [
                {
                    "type": "image",
                    "transfer_method": "remote_url",
                    "url": image_url
                }
            ]
        }
    )
    
    print(f"状态码: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        answer = result.get('answer', '')
        print(f"回答: {answer[:200]}..." if len(answer) > 200 else f"回答: {answer}")
        print("\n✅ 带远程 URL 的对话完成")
    else:
        print(f"响应: {response.text[:500]}")


def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*60)
    print("文件上传功能测试")
    print("="*60)
    
    try:
        # 检查服务
        response = requests.get(f"{PROXY_URL}/health")
        if response.status_code != 200:
            print("❌ 服务不可用")
            return
        print("✅ 服务可用")
        
        # 测试文件上传
        file_id = test_upload_file()
        
        # 测试图片上传
        image_id = test_upload_image()
        
        # 测试带文件的对话
        if file_id:
            test_chat_with_file(file_id)
        
        # 测试带远程 URL 的对话
        # test_chat_with_remote_url()  # 可选，需要网络访问
        
        print("\n" + "="*60)
        print("测试完成")
        print("="*60)
        
    except requests.exceptions.ConnectionError:
        print("❌ 无法连接到服务")
    except Exception as e:
        print(f"❌ 测试出错: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    run_all_tests()
