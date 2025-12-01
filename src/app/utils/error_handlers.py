# -*- coding: utf-8 -*-
"""
全局错误处理器
统一处理各类异常并返回标准格式的错误响应
"""
import json
from flask import jsonify, Response
from loguru import logger

from app.utils.exceptions import (
    ProxyException,
    InvalidRequestError,
    AuthenticationError,
    SessionNotFoundError,
    SessionExpiredError,
    BishengError,
    BishengConnectionError,
    BishengTimeoutError,
    BishengWorkflowError,
    WorkflowNotFoundError,
    format_error_response,
    format_streaming_error
)


def register_error_handlers(app):
    """
    注册全局错误处理器
    
    Args:
        app: Flask 应用实例
    """
    
    @app.errorhandler(InvalidRequestError)
    def handle_invalid_request(error):
        """处理无效请求错误"""
        logger.warning(f"Invalid request: {error.message}")
        return jsonify(format_error_response(error)), error.status_code
    
    @app.errorhandler(AuthenticationError)
    def handle_authentication_error(error):
        """处理认证错误"""
        logger.warning(f"Authentication error: {error.message}")
        return jsonify(format_error_response(error)), error.status_code
    
    @app.errorhandler(SessionNotFoundError)
    def handle_session_not_found(error):
        """处理会话不存在错误"""
        logger.warning(f"Session not found: {error.message}")
        return jsonify(format_error_response(error)), error.status_code
    
    @app.errorhandler(SessionExpiredError)
    def handle_session_expired(error):
        """处理会话过期错误"""
        logger.warning(f"Session expired: {error.message}")
        return jsonify(format_error_response(error)), error.status_code
    
    @app.errorhandler(BishengConnectionError)
    def handle_bisheng_connection_error(error):
        """处理 Bisheng 连接错误"""
        logger.error(f"Bisheng connection error: {error.message}")
        return jsonify(format_error_response(error)), error.status_code
    
    @app.errorhandler(BishengTimeoutError)
    def handle_bisheng_timeout_error(error):
        """处理 Bisheng 超时错误"""
        logger.error(f"Bisheng timeout error: {error.message}")
        return jsonify(format_error_response(error)), error.status_code
    
    @app.errorhandler(WorkflowNotFoundError)
    def handle_workflow_not_found(error):
        """处理工作流不存在错误"""
        logger.error(f"Workflow not found: {error.message}")
        return jsonify(format_error_response(error)), error.status_code
    
    @app.errorhandler(BishengWorkflowError)
    def handle_bisheng_workflow_error(error):
        """处理 Bisheng 工作流错误"""
        logger.error(f"Bisheng workflow error: {error.message}")
        return jsonify(format_error_response(error)), error.status_code
    
    @app.errorhandler(BishengError)
    def handle_bisheng_error(error):
        """处理 Bisheng 通用错误"""
        logger.error(f"Bisheng error: {error.message}")
        return jsonify(format_error_response(error)), error.status_code
    
    @app.errorhandler(ProxyException)
    def handle_proxy_exception(error):
        """处理代理服务异常"""
        logger.error(f"Proxy exception: {error.message}")
        return jsonify(format_error_response(error)), error.status_code
    
    @app.errorhandler(400)
    def handle_bad_request(error):
        """处理 400 错误"""
        return jsonify({
            'code': 'bad_request',
            'message': str(error.description) if hasattr(error, 'description') else 'Bad request',
            'status': 400
        }), 400
    
    @app.errorhandler(404)
    def handle_not_found(error):
        """处理 404 错误"""
        return jsonify({
            'code': 'not_found',
            'message': 'Resource not found',
            'status': 404
        }), 404
    
    @app.errorhandler(405)
    def handle_method_not_allowed(error):
        """处理 405 错误"""
        return jsonify({
            'code': 'method_not_allowed',
            'message': 'Method not allowed',
            'status': 405
        }), 405
    
    @app.errorhandler(500)
    def handle_internal_error(error):
        """处理 500 错误"""
        logger.exception(f"Internal server error: {error}")
        return jsonify({
            'code': 'internal_error',
            'message': 'Internal server error',
            'status': 500
        }), 500
    
    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        """处理未预期的异常"""
        logger.exception(f"Unexpected error: {error}")
        return jsonify({
            'code': 'internal_error',
            'message': 'An unexpected error occurred',
            'status': 500
        }), 500
    
    logger.info("Error handlers registered")


def create_error_response(
    code: str,
    message: str,
    status: int = 500,
    details: dict = None
) -> Response:
    """
    创建错误响应
    
    Args:
        code: 错误代码
        message: 错误消息
        status: HTTP 状态码
        details: 额外详情
        
    Returns:
        Flask Response 对象
    """
    response_data = {
        'code': code,
        'message': message,
        'status': status
    }
    if details:
        response_data['details'] = details
    
    return jsonify(response_data), status


def create_streaming_error_response(
    code: str,
    message: str,
    status: int = 500
) -> Response:
    """
    创建流式错误响应
    
    Args:
        code: 错误代码
        message: 错误消息
        status: HTTP 状态码
        
    Returns:
        Flask Response 对象（SSE 格式）
    """
    error_data = {
        'event': 'error',
        'code': code,
        'message': message,
        'status': status
    }
    
    def generate():
        yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"
    
    return Response(
        generate(),
        mimetype='text/event-stream',
        status=status,
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive'
        }
    )
