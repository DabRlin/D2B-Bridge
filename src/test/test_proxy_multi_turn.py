# -*- coding: utf-8 -*-
"""
测试代理服务的多轮对话功能
通过 Dify API 格式调用代理服务
"""
import requests
import json
import time

# 代理服务地址
PROXY_URL = "http://localhost:8000/v1/chat-messages"

def chat(query: str, conversation_id: str = None, user: str = "test_user"):
    """发送对话请求"""
    print(f"\n{'='*60}")
    print(f"用户: {query}")
    print(f"Conversation ID: {conversation_id or '(新会话)'}")
    print('='*60)
    
    payload = {
        "query": query,
        "user": user,
        "response_mode": "blocking",
        "inputs": {}
    }
    
    if conversation_id:
        payload["conversation_id"] = conversation_id
    
    try:
        response = requests.post(PROXY_URL, json=payload, timeout=60)
        result = response.json()
        
        if response.status_code == 200:
            answer = result.get('answer', '')
            new_conversation_id = result.get('conversation_id', '')
            print(f"\nAI: {answer}")
            print(f"Conversation ID: {new_conversation_id}")
            return new_conversation_id, answer
        else:
            print(f"\n错误: {result}")
            return conversation_id, None
            
    except Exception as e:
        print(f"\n请求失败: {e}")
        return conversation_id, None


def test_multi_turn():
    """测试多轮对话"""
    print("\n" + "="*60)
    print("测试多轮对话（通过代理服务）")
    print("="*60)
    
    # 第1轮：自我介绍
    print("\n--- 第1轮对话 ---")
    conversation_id, answer1 = chat("你好，我叫小明，我是一名程序员")
    
    if not conversation_id:
        print("第1轮对话失败，无法继续测试")
        return
    
    time.sleep(1)  # 等待一下
    
    # 第2轮：询问名字
    print("\n--- 第2轮对话 ---")
    conversation_id2, answer2 = chat("你还记得我叫什么名字吗？", conversation_id=conversation_id)
    
    time.sleep(1)
    
    # 第3轮：询问职业
    print("\n--- 第3轮对话 ---")
    conversation_id3, answer3 = chat("那我的职业是什么？", conversation_id=conversation_id2 or conversation_id)
    
    # 结果汇总
    print("\n" + "="*60)
    print("测试结果汇总")
    print("="*60)
    
    print(f"\n第1轮: 自我介绍")
    print(f"  - 回复: {answer1[:80] if answer1 else 'None'}...")
    
    print(f"\n第2轮: 询问名字")
    print(f"  - 回复: {answer2[:80] if answer2 else 'None'}...")
    if answer2:
        print(f"  - 是否记得'小明': {'是 ✅' if '小明' in answer2 else '否 ❌'}")
    
    print(f"\n第3轮: 询问职业")
    print(f"  - 回复: {answer3[:80] if answer3 else 'None'}...")
    if answer3:
        print(f"  - 是否记得'程序员': {'是 ✅' if '程序员' in answer3 else '否 ❌'}")


def test_streaming_multi_turn():
    """测试流式多轮对话"""
    print("\n" + "="*60)
    print("测试流式多轮对话")
    print("="*60)
    
    conversation_id = None
    answers = []
    queries = [
        "你好，我叫小红，我是一名设计师",
        "你还记得我叫什么名字吗？",
        "那我的职业是什么？"
    ]
    
    for i, query in enumerate(queries, 1):
        print(f"\n--- 第{i}轮对话 ---")
        print(f"用户: {query}")
        
        payload = {
            "query": query,
            "user": "test_user",
            "response_mode": "streaming",
            "inputs": {}
        }
        if conversation_id:
            payload["conversation_id"] = conversation_id
        
        try:
            response = requests.post(PROXY_URL, json=payload, stream=True, timeout=60)
            print("AI: ", end="", flush=True)
            
            full_answer = ""
            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    if line_str.startswith('data:'):
                        try:
                            data = json.loads(line_str[5:].strip())
                            event = data.get('event', '')
                            
                            if event == 'message':
                                answer = data.get('answer', '')
                                print(answer, end="", flush=True)
                                full_answer += answer
                            
                            # 获取 conversation_id
                            if 'conversation_id' in data and not conversation_id:
                                conversation_id = data['conversation_id']
                                
                        except json.JSONDecodeError:
                            pass
            
            print()  # 换行
            print(f"Conversation ID: {conversation_id}")
            answers.append(full_answer)
            
        except Exception as e:
            print(f"\n请求失败: {e}")
            answers.append("")
        
        time.sleep(1)
    
    # 结果汇总
    print("\n" + "="*60)
    print("流式多轮对话测试结果")
    print("="*60)
    
    if len(answers) >= 2:
        print(f"\n第2轮 - 是否记得'小红': {'是 ✅' if '小红' in answers[1] else '否 ❌'}")
    if len(answers) >= 3:
        print(f"第3轮 - 是否记得'设计师': {'是 ✅' if '设计师' in answers[2] else '否 ❌'}")


if __name__ == "__main__":
    import sys
    
    mode = sys.argv[1] if len(sys.argv) > 1 else "blocking"
    
    print("代理服务多轮对话测试")
    print(f"模式: {mode}")
    print()
    
    if mode == "streaming":
        test_streaming_multi_turn()
    else:
        test_multi_turn()
