# -*- coding: utf-8 -*-
"""
自定义异常类
统一错误处理和错误响应格式
"""
from typing import Optional, Dict, Any


class ProxyException(Exception):
    """代理服务基础异常"""
    
    def __init__(
        self, 
        message: str, 
        code: str = "internal_error",
        status_code: int = 500,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        result = {
            "code": self.code,
            "message": self.message,
            "status": self.status_code
        }
        if self.details:
            result["details"] = self.details
        return result


# ============ 请求相关异常 ============

class InvalidRequestError(ProxyException):
    """无效请求异常"""
    
    def __init__(self, message: str, field: str = None):
        details = {"field": field} if field else None
        super().__init__(
            message=message,
            code="invalid_request",
            status_code=400,
            details=details
        )


class AuthenticationError(ProxyException):
    """认证失败异常"""
    
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(
            message=message,
            code="authentication_error",
            status_code=401
        )


# ============ 会话相关异常 ============

class SessionNotFoundError(ProxyException):
    """会话不存在异常"""
    
    def __init__(self, conversation_id: str):
        super().__init__(
            message=f"Conversation not found: {conversation_id}",
            code="conversation_not_found",
            status_code=404,
            details={"conversation_id": conversation_id}
        )


class SessionExpiredError(ProxyException):
    """会话过期异常"""
    
    def __init__(self, conversation_id: str):
        super().__init__(
            message=f"Conversation expired: {conversation_id}",
            code="conversation_expired",
            status_code=410,
            details={"conversation_id": conversation_id}
        )


# ============ Bisheng 相关异常 ============

class BishengError(ProxyException):
    """Bisheng API 基础异常"""
    pass


class BishengConnectionError(BishengError):
    """Bisheng 连接失败异常"""
    
    def __init__(self, message: str = "Failed to connect to Bisheng service"):
        super().__init__(
            message=message,
            code="bisheng_connection_error",
            status_code=503
        )


class BishengTimeoutError(BishengError):
    """Bisheng 请求超时异常"""
    
    def __init__(self, timeout: int = None):
        message = f"Bisheng request timeout after {timeout}s" if timeout else "Bisheng request timeout"
        super().__init__(
            message=message,
            code="bisheng_timeout",
            status_code=504,
            details={"timeout": timeout} if timeout else None
        )


class BishengWorkflowError(BishengError):
    """Bisheng 工作流执行异常"""
    
    def __init__(self, message: str, workflow_id: str = None, error_code: int = None):
        details = {}
        if workflow_id:
            details["workflow_id"] = workflow_id
        if error_code:
            details["bisheng_error_code"] = error_code
        
        super().__init__(
            message=message,
            code="workflow_error",
            status_code=500,
            details=details if details else None
        )


class WorkflowNotFoundError(BishengError):
    """工作流不存在异常"""
    
    def __init__(self, workflow_id: str):
        super().__init__(
            message=f"Workflow not found: {workflow_id}",
            code="workflow_not_found",
            status_code=404,
            details={"workflow_id": workflow_id}
        )


class InputNodeNotFoundError(BishengError):
    """输入节点不存在异常"""
    
    def __init__(self, workflow_id: str):
        super().__init__(
            message=f"Input node not found in workflow: {workflow_id}",
            code="input_node_not_found",
            status_code=500,
            details={"workflow_id": workflow_id}
        )


# ============ 错误响应格式化 ============

def format_error_response(error: Exception) -> Dict[str, Any]:
    """
    格式化错误响应
    
    Args:
        error: 异常对象
        
    Returns:
        Dify 格式的错误响应字典
    """
    if isinstance(error, ProxyException):
        return error.to_dict()
    
    # 处理其他异常
    return {
        "code": "internal_error",
        "message": str(error),
        "status": 500
    }


def format_streaming_error(error: Exception) -> str:
    """
    格式化流式错误响应
    
    Args:
        error: 异常对象
        
    Returns:
        SSE 格式的错误数据
    """
    import json
    
    if isinstance(error, ProxyException):
        error_data = {
            "event": "error",
            "code": error.code,
            "message": error.message,
            "status": error.status_code
        }
    else:
        error_data = {
            "event": "error",
            "code": "internal_error",
            "message": str(error),
            "status": 500
        }
    
    return f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"
