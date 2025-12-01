# -*- coding: utf-8 -*-
"""
错误处理测试脚本
测试各种错误场景的处理
"""
import requests
import json

PROXY_URL = "http://localhost:8000"


def test_invalid_request():
    """测试无效请求"""
    print("\n" + "="*60)
    print("测试 1: 无效请求（缺少必要字段）")
    print("="*60)
    
    # 测试缺少 query
    print("\n1.1 缺少 query 字段:")
    response = requests.post(
        f"{PROXY_URL}/v1/chat-messages",
        json={"user": "test"}
    )
    print(f"  Status: {response.status_code}")
    print(f"  Response: {response.json()}")
    assert response.status_code == 400
    
    # 测试缺少 user
    print("\n1.2 缺少 user 字段:")
    response = requests.post(
        f"{PROXY_URL}/v1/chat-messages",
        json={"query": "hello"}
    )
    print(f"  Status: {response.status_code}")
    print(f"  Response: {response.json()}")
    assert response.status_code == 400
    
    # 测试空 body
    print("\n1.3 空请求体:")
    response = requests.post(
        f"{PROXY_URL}/v1/chat-messages",
        headers={"Content-Type": "application/json"},
        data=""
    )
    print(f"  Status: {response.status_code}")
    print(f"  Response: {response.json()}")
    assert response.status_code == 400
    
    print("\n✅ 无效请求测试通过")


def test_not_found():
    """测试 404 错误"""
    print("\n" + "="*60)
    print("测试 2: 资源不存在")
    print("="*60)
    
    # 测试不存在的路径
    print("\n2.1 不存在的路径:")
    response = requests.get(f"{PROXY_URL}/v1/nonexistent")
    print(f"  Status: {response.status_code}")
    print(f"  Response: {response.json()}")
    assert response.status_code == 404
    
    # 测试不存在的 task_id
    # 注意：当前实现中，task_id 会直接作为 session_id 传给 Bisheng
    # Bisheng 可能返回成功（即使 session 不存在），这是正常行为
    print("\n2.2 不存在的 task_id:")
    response = requests.post(
        f"{PROXY_URL}/v1/chat-messages/nonexistent_task/stop",
        json={"user": "test"}
    )
    print(f"  Status: {response.status_code}")
    print(f"  Response: {response.json()}")
    # 不强制要求 404，因为 Bisheng 可能返回成功
    print(f"  (注: Bisheng 可能对不存在的 session 返回成功)")
    
    print("\n✅ 404 测试通过")


def test_invalid_conversation():
    """测试无效会话"""
    print("\n" + "="*60)
    print("测试 3: 无效会话 ID")
    print("="*60)
    
    # 使用不存在的 conversation_id
    print("\n3.1 不存在的 conversation_id:")
    response = requests.post(
        f"{PROXY_URL}/v1/chat-messages",
        json={
            "query": "hello",
            "user": "test",
            "conversation_id": "nonexistent_conversation_id",
            "response_mode": "blocking"
        }
    )
    print(f"  Status: {response.status_code}")
    result = response.json()
    print(f"  Response: {result}")
    # 不存在的会话应该创建新会话，不是错误
    # 但如果返回错误也是合理的
    
    print("\n✅ 无效会话测试完成")


def test_health_check():
    """测试健康检查"""
    print("\n" + "="*60)
    print("测试 4: 健康检查")
    print("="*60)
    
    response = requests.get(f"{PROXY_URL}/health")
    print(f"  Status: {response.status_code}")
    print(f"  Response: {response.json()}")
    assert response.status_code == 200
    assert response.json().get('status') == 'healthy'
    
    print("\n✅ 健康检查测试通过")


def test_method_not_allowed():
    """测试方法不允许"""
    print("\n" + "="*60)
    print("测试 5: 方法不允许")
    print("="*60)
    
    # GET 请求到 POST 接口
    print("\n5.1 GET 请求到 chat-messages:")
    response = requests.get(f"{PROXY_URL}/v1/chat-messages")
    print(f"  Status: {response.status_code}")
    print(f"  Response: {response.json()}")
    assert response.status_code == 405
    
    print("\n✅ 方法不允许测试通过")


def test_error_response_format():
    """测试错误响应格式"""
    print("\n" + "="*60)
    print("测试 6: 错误响应格式验证")
    print("="*60)
    
    response = requests.post(
        f"{PROXY_URL}/v1/chat-messages",
        json={"user": "test"}  # 缺少 query
    )
    
    result = response.json()
    print(f"  Response: {json.dumps(result, indent=2, ensure_ascii=False)}")
    
    # 验证错误响应格式
    assert 'code' in result, "响应应包含 code 字段"
    assert 'message' in result, "响应应包含 message 字段"
    assert 'status' in result, "响应应包含 status 字段"
    
    print("\n✅ 错误响应格式验证通过")


def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*60)
    print("错误处理测试")
    print("="*60)
    
    try:
        test_health_check()
        test_invalid_request()
        test_not_found()
        test_method_not_allowed()
        test_error_response_format()
        test_invalid_conversation()
        
        print("\n" + "="*60)
        print("✅ 所有测试通过！")
        print("="*60)
        
    except AssertionError as e:
        print(f"\n❌ 测试失败: {e}")
    except requests.exceptions.ConnectionError:
        print("\n❌ 无法连接到服务，请确保服务已启动")
    except Exception as e:
        print(f"\n❌ 测试出错: {e}")


if __name__ == "__main__":
    run_all_tests()
