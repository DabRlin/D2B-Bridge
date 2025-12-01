# -*- coding: utf-8 -*-
"""
简单的停止接口测试
"""
import requests
import json
import time
import threading

PROXY_URL = "http://localhost:8000"


def test_stop_during_streaming():
    """测试在流式响应过程中停止"""
    print("\n" + "="*60)
    print("测试: 流式响应中停止")
    print("="*60)
    
    # 共享变量
    task_id = None
    task_id_ready = threading.Event()
    stop_sent = threading.Event()
    
    def receive_stream():
        nonlocal task_id
        
        print("\n[接收线程] 发送流式请求...")
        response = requests.post(
            f"{PROXY_URL}/v1/chat-messages",
            json={
                "query": "请详细介绍一下人工智能的发展历史，从1950年代到现在，包括重要的里程碑事件、关键人物、技术突破等，尽可能详细",
                "user": "test_user",
                "response_mode": "streaming"
            },
            stream=True,
            timeout=120
        )
        
        message_count = 0
        total_chars = 0
        
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data:'):
                    data_str = line_str[5:].strip()
                    if data_str:
                        try:
                            event = json.loads(data_str)
                            event_type = event.get('event', '')
                            
                            # 获取 task_id
                            if 'task_id' in event and not task_id:
                                task_id = event['task_id']
                                print(f"[接收线程] 获取到 task_id: {task_id}")
                                task_id_ready.set()
                            
                            if event_type == 'message':
                                answer = event.get('answer', '')
                                message_count += 1
                                total_chars += len(answer)
                                print(f"[接收线程] 消息 #{message_count}: {len(answer)} 字符")
                                
                            elif event_type == 'message_end':
                                print("[接收线程] 收到 message_end")
                                break
                            elif event_type == 'workflow_started':
                                print("[接收线程] 收到 workflow_started")
                            elif event_type == 'error':
                                print(f"[接收线程] 收到错误: {event.get('message', '')}")
                                break
                                
                        except json.JSONDecodeError as e:
                            print(f"[接收线程] JSON 解析错误: {e}")
        
        print(f"\n[接收线程] 完成: 收到 {message_count} 条消息, 共 {total_chars} 字符")
        return message_count, total_chars
    
    def send_stop():
        # 等待 task_id
        print("[停止线程] 等待 task_id...")
        if not task_id_ready.wait(timeout=30):
            print("[停止线程] 超时，未获取到 task_id")
            return
        
        # 等待一些消息产生
        time.sleep(2)
        
        print(f"\n[停止线程] 发送停止请求，task_id: {task_id}")
        response = requests.post(
            f"{PROXY_URL}/v1/chat-messages/{task_id}/stop",
            json={"user": "test_user"}
        )
        print(f"[停止线程] 停止响应: {response.status_code} - {response.json()}")
        stop_sent.set()
    
    # 启动线程
    receive_thread = threading.Thread(target=receive_stream)
    stop_thread = threading.Thread(target=send_stop)
    
    receive_thread.start()
    time.sleep(0.1)
    stop_thread.start()
    
    receive_thread.join(timeout=120)
    stop_thread.join(timeout=10)
    
    print("\n" + "="*60)
    print("测试完成")
    print("="*60)


if __name__ == "__main__":
    # 检查服务
    try:
        response = requests.get(f"{PROXY_URL}/health")
        if response.status_code == 200:
            print("✅ 服务可用")
            test_stop_during_streaming()
        else:
            print("❌ 服务不可用")
    except requests.exceptions.ConnectionError:
        print("❌ 无法连接到服务")
