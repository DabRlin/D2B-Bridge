# -*- coding: utf-8 -*-
"""调试流式响应"""
import requests
import json
import os
from dotenv import load_dotenv

load_dotenv()

# 直接测试 Bisheng API
BISHENG_URL = os.getenv('BISHENG_BASE_URL', 'http://192.168.0.243:3001')
WORKFLOW_ID = os.getenv('BISHENG_DEFAULT_WORKFLOW_ID', '93a40291edef45b68ad7c34d11778b51')

print(f"Bisheng URL: {BISHENG_URL}")
print(f"Workflow ID: {WORKFLOW_ID}")

# 阶段1：启动工作流
url = f'{BISHENG_URL}/api/v2/workflow/invoke'
payload1 = {
    'workflow_id': WORKFLOW_ID,
    'stream': True
}

print('\n[Phase 1] Starting workflow...')
response1 = requests.post(url, json=payload1, stream=True, timeout=60)
print(f'Status: {response1.status_code}')

session_id = None
input_node_id = None

for i, line in enumerate(response1.iter_lines()):
    if line:
        line_str = line.decode('utf-8')
        if line_str.startswith('data:'):
            data_str = line_str[5:].strip()
            if data_str:
                try:
                    event = json.loads(data_str)
                    # 事件格式: {'session_id': '...', 'data': {'event': '...', ...}}
                    if 'session_id' in event:
                        session_id = event['session_id']
                    
                    data = event.get('data', event)
                    event_type = data.get('event', '')
                    print(f'  [{i}] {event_type}: {str(event)[:150]}')
                    
                    if event_type == 'input':
                        input_node_id = data.get('node_id')
                except:
                    pass

print(f'\nSession ID: {session_id}')
print(f'Input Node ID: {input_node_id}')

if not session_id or not input_node_id:
    print('Failed to get session_id or input_node_id')
    exit(1)

# 阶段2：提交用户输入
payload2 = {
    'workflow_id': WORKFLOW_ID,
    'session_id': session_id,
    'stream': True,
    'input': {
        input_node_id: {
            'user_input': 'hello'
        }
    }
}

print('\n[Phase 2] Submitting input...')
response2 = requests.post(url, json=payload2, stream=True, timeout=60)
print(f'Status: {response2.status_code}')

for i, line in enumerate(response2.iter_lines()):
    if line:
        line_str = line.decode('utf-8')
        if line_str.startswith('data:'):
            data_str = line_str[5:].strip()
            if data_str:
                try:
                    event = json.loads(data_str)
                    event_type = event.get('event', '')
                    print(f'  [{i}] {event_type}: {str(event)[:200]}')
                except:
                    pass
    if i > 50:
        print('  ... (truncated)')
        break

print('\nDone')
