# -*- coding: utf-8 -*-
"""
测试 Bisheng 多轮会话机制（使用助手节点）
"""
import os
import sys
import requests
import json

# 本地环境配置
base_url = "http://192.168.0.243:3001"
workflow_id = "93a40291edef45b68ad7c34d11778b51"  # 助手节点工作流
url = f"{base_url}/api/v2/workflow/invoke"

print(f"Bisheng URL: {base_url}")
print(f"工作流 ID: {workflow_id}")

def call_workflow(user_input: str, session_id: str = None, input_node_id: str = None):
    """
    调用工作流
    - 如果没有 session_id：两阶段调用（先启动，再提交输入）
    - 如果有 session_id 和 input_node_id：直接提交输入（继续对话）
    """
    print(f"\n{'='*60}")
    print(f"用户输入: {user_input}")
    print(f"Session ID: {session_id or '(新会话)'}")
    print('='*60)
    
    # 如果已有 session_id 和 input_node_id，直接提交输入（继续对话）
    if session_id and input_node_id:
        print("\n[继续对话] 直接提交用户输入...")
        payload = {
            "workflow_id": workflow_id,
            "session_id": session_id,
            "stream": False,
            "input": {
                input_node_id: {
                    "user_input": user_input
                }
            }
        }
        response = requests.post(url, json=payload)
        result = response.json()
        data = result.get('data', {})
        new_session_id = data.get('session_id', session_id)
        events = data.get('events', [])
    else:
        # 阶段1：启动工作流
        payload1 = {
            "workflow_id": workflow_id,
            "stream": False
        }
        if session_id:
            payload1["session_id"] = session_id
        
        print("\n[阶段1] 启动工作流...")
        response1 = requests.post(url, json=payload1)
        result1 = response1.json()
        
        # 提取 session_id 和 input_node_id
        data = result1.get('data', {})
        new_session_id = data.get('session_id', '')
        events = data.get('events', [])
    
    # 从事件中提取 input_node_id（用于下一轮对话）
    next_input_node_id = None
    for event in events:
        if event.get('event') == 'input':
            next_input_node_id = event.get('node_id')
            break
    
    print(f"  Session ID: {new_session_id}")
    print(f"  Next Input Node ID: {next_input_node_id}")
    
    # 如果是继续对话模式，已经提交了输入，直接提取回复
    if session_id and input_node_id:
        answer = None
        for event in events:
            event_type = event.get('event', '')
            if event_type in ['output_msg', 'stream_msg']:
                output = event.get('output_schema', {})
                msg = output.get('message', '')
                if msg:
                    answer = msg
        print(f"\n[回复] {answer}")
        return new_session_id, answer, next_input_node_id
    
    # 新会话模式：需要阶段2提交输入
    if not next_input_node_id:
        print("  [警告] 未找到 input 节点，工作流可能不需要输入")
        return new_session_id, None, None
    
    # 阶段2：提交用户输入
    payload2 = {
        "workflow_id": workflow_id,
        "session_id": new_session_id,
        "stream": False,
        "input": {
            next_input_node_id: {
                "user_input": user_input
            }
        }
    }
    
    print("\n[阶段2] 提交用户输入...")
    response2 = requests.post(url, json=payload2)
    result2 = response2.json()
    
    # 提取回复和下一轮的 input_node_id
    data2 = result2.get('data', {})
    events2 = data2.get('events', [])
    
    answer = None
    final_input_node_id = None
    for event in events2:
        event_type = event.get('event', '')
        if event_type in ['output_msg', 'stream_msg']:
            output = event.get('output_schema', {})
            msg = output.get('message', '')
            if msg:
                answer = msg
        if event_type == 'input':
            final_input_node_id = event.get('node_id')
    
    print(f"\n[回复] {answer}")
    print(f"  下一轮 Input Node ID: {final_input_node_id}")
    
    return new_session_id, answer, final_input_node_id


# ============================================================
# 测试多轮对话（使用循环工作流）
# ============================================================

print("\n" + "="*60)
print("测试: 复用 session_id + input_node_id（循环工作流）")
print("="*60)

print("\n--- 第1轮对话（新会话）---")
session_id, answer1, input_node_id = call_workflow("你好，我叫小明")

print("\n--- 第2轮对话（继续对话）---")
if session_id and input_node_id:
    session_id2, answer2, input_node_id2 = call_workflow(
        "你还记得我叫什么名字吗？", 
        session_id=session_id, 
        input_node_id=input_node_id
    )
else:
    print("  [错误] 无法继续对话，缺少 session_id 或 input_node_id")
    session_id2, answer2, input_node_id2 = None, None, None

print("\n--- 第3轮对话（继续对话）---")
if session_id2 and input_node_id2:
    session_id3, answer3, input_node_id3 = call_workflow(
        "那我刚才问了你什么问题？", 
        session_id=session_id2, 
        input_node_id=input_node_id2
    )
else:
    print("  [错误] 无法继续对话，缺少 session_id 或 input_node_id")
    session_id3, answer3 = None, None

print("\n" + "="*60)
print("测试结果汇总")
print("="*60)
print(f"\n第1轮: 自我介绍'小明'")
print(f"  - 回复: {answer1[:50] if answer1 else 'None'}...")
print(f"\n第2轮: 询问名字")
print(f"  - 回复: {answer2[:50] if answer2 else 'None'}...")
print(f"  - 是否记得'小明': {'是' if answer2 and '小明' in answer2 else '否'}")
print(f"\n第3轮: 询问上一个问题")
print(f"  - 回复: {answer3[:50] if answer3 else 'None'}...")
