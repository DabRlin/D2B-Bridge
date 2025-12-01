# -*- coding: utf-8 -*-
"""调试 MD 文件上传"""
import requests
import json

PROXY_URL = "http://localhost:8000"

# 使用用户的 md 文件
file_path = r'C:\Users\Think centre\Desktop\节点比较文档.md'

print('=== Step 1: Upload MD file ===')
with open(file_path, 'rb') as f:
    file_content = f.read()
    print(f'File size: {len(file_content)} bytes')

with open(file_path, 'rb') as f:
    resp = requests.post(f'{PROXY_URL}/v1/files/upload', 
        files={'file': (file_path.split('\\')[-1], f, 'text/markdown')}, 
        data={'user': 'test'})

print(f'Upload status: {resp.status_code}')
print(f'Upload response: {json.dumps(resp.json(), indent=2, ensure_ascii=False)}')

if resp.status_code != 201:
    print('Upload failed!')
    exit(1)

file_id = resp.json().get('id')
print(f'File ID: {file_id}')

print('\n=== Step 2: Check Bisheng path ===')
resp2 = requests.get(f'{PROXY_URL}/v1/files/{file_id}/bisheng_path')
print(f'Bisheng path response: {resp2.json()}')

print('\n=== Step 3: Chat with MD file ===')
payload = {
    'query': '请总结这个文档的主要内容',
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

resp3 = requests.post(f'{PROXY_URL}/v1/chat-messages', json=payload)
print(f'Chat status: {resp3.status_code}')
result = resp3.json()
answer = result.get('answer', 'No answer')
print(f'Answer:\n{answer}')
