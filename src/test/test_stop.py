# -*- coding: utf-8 -*-
"""
停止接口测试脚本
测试流式响应的停止功能
"""
import requests
import json
import time
import threading

PROXY_URL = "http://localhost:8000"


def test_stop_streaming():
    """测试停止流式响应"""
    print("\n" + "="*60)
    print("测试: 停止流式响应")
    print("="*60)
    
    # 使用 Event 来同步线程
    task_id_event = threading.Event()
    task_id_holder = {'value': None}
    conversation_id_holder = {'value': None}
    stop_called_holder = {'value': False}
    messages_received = []
    stream_stopped = threading.Event()
    
    def stream_request():
        """发送流式请求"""
        
        response = requests.post(
            f"{PROXY_URL}/v1/chat-messages",
            json={
                "query": "请非常详细地介绍一下Python编程语言的历史、特点、应用场景、优缺点、生态系统、未来发展方向等各个方面，越详细越好，至少写2000字",
                "user": "test_user",
                "response_mode": "streaming"
            },
            stream=True
        )
        
        print("\n开始接收流式响应...")
        
        for line in response.iter_lines():
            if stream_stopped.is_set():
                print("流式响应被标记为停止")
                break
                
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data:'):
                    data_str = line_str[5:].strip()
                    if data_str:
                        try:
                            event = json.loads(data_str)
                            event_type = event.get('event', '')
                            
                            # 获取 task_id
                            if 'task_id' in event and not task_id_holder['value']:
                                task_id_holder['value'] = event['task_id']
                                print(f"获取到 task_id: {task_id_holder['value']}")
                                task_id_event.set()  # 通知停止线程
                            
                            # 获取 conversation_id
                            if 'conversation_id' in event and not conversation_id_holder['value']:
                                conversation_id_holder['value'] = event['conversation_id']
                                print(f"获取到 conversation_id: {conversation_id_holder['value']}")
                            
                            if event_type == 'message':
                                answer = event.get('answer', '')
                                messages_received.append(answer)
                                print(f"收到消息片段 ({len(answer)} 字符)")
                            elif event_type == 'message_end':
                                print("收到 message_end 事件")
                                break
                            elif event_type == 'workflow_started':
                                print("收到 workflow_started 事件")
                            elif event_type == 'workflow_finished':
                                print("收到 workflow_finished 事件")
                            elif event_type == 'error':
                                print(f"收到错误: {event}")
                                break
                                
                        except json.JSONDecodeError as e:
                            print(f"JSON 解析错误: {e}")
    
    def stop_request():
        """发送停止请求"""
        
        # 等待获取到 task_id
        print("等待获取 task_id...")
        got_task_id = task_id_event.wait(timeout=10)
        
        if not got_task_id or not task_id_holder['value']:
            print("未能获取到 task_id，无法发送停止请求")
            return
        
        # 等待一小段时间，让流式响应产生一些内容
        time.sleep(1)
        
        task_id = task_id_holder['value']
        print(f"\n>>> 发送停止请求，task_id: {task_id}")
        
        response = requests.post(
            f"{PROXY_URL}/v1/chat-messages/{task_id}/stop",
            json={"user": "test_user"}
        )
        
        stop_called_holder['value'] = True
        stream_stopped.set()
        print(f">>> 停止请求响应: {response.status_code}")
        print(f">>> 响应内容: {response.json()}")
    
    # 启动流式请求线程（先启动）
    stream_thread = threading.Thread(target=stream_request)
    stream_thread.start()
    
    # 稍等一下确保流式请求已经开始
    time.sleep(0.1)
    
    # 启动停止请求线程
    stop_thread = threading.Thread(target=stop_request)
    stop_thread.start()
    
    # 等待两个线程完成
    stream_thread.join(timeout=30)
    stop_thread.join(timeout=15)
    
    # 输出结果
    print("\n" + "-"*40)
    print("测试结果:")
    print(f"  - task_id: {task_id_holder['value']}")
    print(f"  - conversation_id: {conversation_id_holder['value']}")
    print(f"  - 停止请求已发送: {stop_called_holder['value']}")
    print(f"  - 收到消息片段数: {len(messages_received)}")
    
    total_chars = sum(len(m) for m in messages_received)
    print(f"  - 总字符数: {total_chars}")
    
    if stop_called_holder['value']:
        if total_chars < 1000:
            print("\n✅ 停止功能可能生效（响应被截断）")
        else:
            print("\n⚠️ 响应较长，停止可能未完全生效或响应太快")
    else:
        print("\n❌ 停止请求未发送")


def test_stop_nonexistent_task():
    """测试停止不存在的任务"""
    print("\n" + "="*60)
    print("测试: 停止不存在的任务")
    print("="*60)
    
    fake_task_id = "nonexistent_task_12345"
    
    response = requests.post(
        f"{PROXY_URL}/v1/chat-messages/{fake_task_id}/stop",
        json={"user": "test_user"}
    )
    
    print(f"状态码: {response.status_code}")
    print(f"响应: {response.json()}")
    
    # 由于兼容旧逻辑，不存在的 task_id 会直接作为 session_id 使用
    # Bisheng 可能返回成功
    print("\n(注: 不存在的 task_id 会作为 session_id 直接传给 Bisheng)")


def test_stop_after_complete():
    """测试在响应完成后停止"""
    print("\n" + "="*60)
    print("测试: 响应完成后停止")
    print("="*60)
    
    # 先发送一个简短的请求
    print("\n1. 发送简短请求...")
    response = requests.post(
        f"{PROXY_URL}/v1/chat-messages",
        json={
            "query": "你好",
            "user": "test_user",
            "response_mode": "streaming"
        },
        stream=True
    )
    
    task_id = None
    for line in response.iter_lines():
        if line:
            line_str = line.decode('utf-8')
            if line_str.startswith('data:'):
                data_str = line_str[5:].strip()
                if data_str:
                    try:
                        event = json.loads(data_str)
                        if 'task_id' in event:
                            task_id = event['task_id']
                        if event.get('event') == 'message_end':
                            break
                    except:
                        pass
    
    print(f"   响应完成，task_id: {task_id}")
    
    # 等待一小段时间
    time.sleep(0.5)
    
    # 尝试停止已完成的任务
    print("\n2. 尝试停止已完成的任务...")
    if task_id:
        response = requests.post(
            f"{PROXY_URL}/v1/chat-messages/{task_id}/stop",
            json={"user": "test_user"}
        )
        print(f"   状态码: {response.status_code}")
        print(f"   响应: {response.json()}")
    else:
        print("   未获取到 task_id")


def test_task_id_mapping():
    """测试 task_id 映射功能"""
    print("\n" + "="*60)
    print("测试: task_id 映射功能")
    print("="*60)
    
    # 发送一个流式请求，获取 task_id
    print("\n1. 发送流式请求...")
    response = requests.post(
        f"{PROXY_URL}/v1/chat-messages",
        json={
            "query": "你好",
            "user": "test_user",
            "response_mode": "streaming"
        },
        stream=True
    )
    
    task_id = None
    conversation_id = None
    
    for line in response.iter_lines():
        if line:
            line_str = line.decode('utf-8')
            if line_str.startswith('data:'):
                data_str = line_str[5:].strip()
                if data_str:
                    try:
                        event = json.loads(data_str)
                        if 'task_id' in event and not task_id:
                            task_id = event['task_id']
                        if 'conversation_id' in event and not conversation_id:
                            conversation_id = event['conversation_id']
                        if event.get('event') == 'message_end':
                            break
                    except:
                        pass
    
    print(f"   task_id: {task_id}")
    print(f"   conversation_id: {conversation_id}")
    
    if not task_id:
        print("❌ 未获取到 task_id")
        return
    
    # 使用获取到的 task_id 调用停止接口
    print("\n2. 使用 task_id 调用停止接口...")
    response = requests.post(
        f"{PROXY_URL}/v1/chat-messages/{task_id}/stop",
        json={"user": "test_user"}
    )
    
    print(f"   状态码: {response.status_code}")
    print(f"   响应: {response.json()}")
    
    if response.status_code == 200:
        print("\n✅ task_id 映射功能正常")
    else:
        print("\n❌ task_id 映射可能有问题")


def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*60)
    print("停止接口测试")
    print("="*60)
    
    try:
        # 先检查服务是否可用
        response = requests.get(f"{PROXY_URL}/health")
        if response.status_code != 200:
            print("❌ 服务不可用")
            return
        print("✅ 服务可用")
        
        test_task_id_mapping()
        test_stop_nonexistent_task()
        test_stop_after_complete()
        test_stop_streaming()
        
        print("\n" + "="*60)
        print("测试完成")
        print("="*60)
        
    except requests.exceptions.ConnectionError:
        print("❌ 无法连接到服务，请确保服务已启动")
    except Exception as e:
        print(f"❌ 测试出错: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    run_all_tests()
