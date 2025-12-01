# -*- coding: utf-8 -*-
"""
直接测试 Bisheng API - 两阶段调用
"""
import requests
import json

url = "http://192.168.0.243:3001/api/v2/workflow/invoke"
workflow_id = "dc442a04ada04c9d8b2af04ca20b6c19"

print("=" * 60)
print("阶段1: 启动工作流，获取 session_id 和 input_schema")
print("=" * 60)

# 第一次调用：启动工作流
payload1 = {
    "workflow_id": workflow_id,
    "stream": False  # 非流式，方便解析
}

response1 = requests.post(url, json=payload1)
result1 = response1.json()
print(f"Response: {json.dumps(result1, indent=2, ensure_ascii=False)}")

# 提取 session_id
session_id = result1.get('data', {}).get('session_id')
print(f"\n提取到 session_id: {session_id}")

# 查看需要的输入
events = result1.get('data', {}).get('events', [])
for event in events:
    if event.get('event') == 'input':
        print(f"输入节点 ID: {event.get('node_id')}")
        print(f"输入结构: {json.dumps(event.get('input_schema'), indent=2, ensure_ascii=False)}")

print("\n")
print("=" * 60)
print("阶段2: 提交用户输入，继续执行工作流")
print("=" * 60)

# 第二次调用：提交输入
payload2 = {
    "workflow_id": workflow_id,
    "session_id": session_id,
    "stream": True,
    "input": {
        "input_10996": {  # 使用实际的输入节点 ID
            "user_input": "你好，请介绍一下你自己"
        }
    }
}

print(f"Request payload: {json.dumps(payload2, indent=2, ensure_ascii=False)}")
print("\n流式响应:")

response2 = requests.post(url, json=payload2, stream=True)
print(f"Status: {response2.status_code}")

for line in response2.iter_lines():
    if line:
        line_str = line.decode('utf-8')
        if line_str.startswith('data:'):
            try:
                data = json.loads(line_str[5:].strip())
                event_type = data.get('data', {}).get('event', '')
                print(f"\n[{event_type}] {json.dumps(data, indent=2, ensure_ascii=False)[:500]}")
            except:
                print(f"Raw: {line_str}")
