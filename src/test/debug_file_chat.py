# -*- coding: utf-8 -*-
"""调试文件上传和对话"""
import requests
import json
import time

PROXY_URL = "http://localhost:8000"

# 1. 上传文件
print('=== Step 1: Upload file ===')
resp = requests.post(f'{PROXY_URL}/v1/files/upload', 
    files={'file': ('test.txt', b'Hello World Content for testing file upload feature', 'text/plain')}, 
    data={'user': 'test'})
file_id = resp.json().get('id')
print(f'File ID: {file_id}')

time.sleep(1)

# 2. 检查 Bisheng 路径
print('\n=== Step 2: Check Bisheng path ===')
resp2 = requests.get(f'{PROXY_URL}/v1/files/{file_id}/bisheng_path')
print(f'Bisheng path: {resp2.json()}')

time.sleep(1)

# 3. 发送带文件的请求
print('\n=== Step 3: Chat with file ===')
payload = {
    'query': 'What is in this file?',
    'user': 'test',
    'response_mode': 'blocking',
    'files': [
        {
            'type': 'document',
            'transfer_method': 'local_file',
            'upload_file_id': file_id
        }
    ]
}
print(f'Payload: {json.dumps(payload, indent=2)}')

resp3 = requests.post(f'{PROXY_URL}/v1/chat-messages', json=payload)
print(f'Status: {resp3.status_code}')
result = resp3.json()
print(f'Answer: {result.get("answer", "No answer")}')
