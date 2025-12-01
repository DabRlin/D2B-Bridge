# -*- coding: utf-8 -*-
"""
对话消息相关路由
对应 Dify API:
- POST /chat-messages
- POST /chat-messages/:task_id/stop
"""
from flask import request, Response, jsonify
from loguru import logger

from app.routers import api_v1
from app.models.dify_models import DifyChatRequest, DifyStopRequest
from app.models.bisheng_models import BishengInvokeRequest
from app.services.bisheng_client import bisheng_client
from app.services.request_transformer import request_transformer
from app.services.response_transformer import response_transformer
from app.utils.session import session_manager
from app.utils.exceptions import (
    InvalidRequestError,
    SessionExpiredError,
    format_streaming_error
)
from app.utils.error_handlers import create_error_response, create_streaming_error_response


@api_v1.route('/chat-messages', methods=['POST'])
def chat_messages():
    """
    发送对话消息
    
    Dify API: POST /v1/chat-messages
    
    Request Body:
    {
        "inputs": {},
        "query": "用户问题",
        "response_mode": "streaming" | "blocking",
        "conversation_id": "会话ID（可选）",
        "user": "用户标识",
        "files": []
    }
    """
    try:
        # 解析请求
        try:
            data = request.get_json(force=True, silent=True)
        except Exception:
            data = None
        
        if not data:
            raise InvalidRequestError("Invalid or empty JSON body", field="body")
        
        # 验证必要字段
        if 'query' not in data:
            raise InvalidRequestError("query is required", field="query")
        if 'user' not in data:
            raise InvalidRequestError("user is required", field="user")
        
        # 构建 Dify 请求模型
        files_data = data.get('files')
        logger.debug(f"Raw files data from request: {files_data}")
        
        dify_request = DifyChatRequest(
            inputs=data.get('inputs', {}),
            query=data['query'],
            response_mode=data.get('response_mode', 'streaming'),
            conversation_id=data.get('conversation_id'),
            user=data['user'],
            files=files_data,
            auto_generate_name=data.get('auto_generate_name', True)
        )
        
        logger.info(f"Chat request from user: {dify_request.user}, query: {dify_request.query[:50]}...")
        if dify_request.files:
            logger.info(f"Request includes {len(dify_request.files)} files")
        
        # 转换为 Bisheng 请求
        bisheng_request = request_transformer.transform_chat_request(dify_request)
        
        # 根据响应模式处理
        if dify_request.response_mode == 'streaming':
            return _handle_streaming_response(bisheng_request, dify_request)
        else:
            return _handle_blocking_response(bisheng_request, dify_request)
            
    except InvalidRequestError:
        # 让全局错误处理器处理
        raise
    except Exception as e:
        logger.exception(f"Chat messages error: {e}")
        return create_error_response(
            code='internal_error',
            message=str(e),
            status=500
        )


def _handle_streaming_response(
    bisheng_request: BishengInvokeRequest,
    dify_request: DifyChatRequest
) -> Response:
    """处理流式响应（使用两阶段调用，支持多轮对话）"""
    from app.config import config
    
    def generate():
        try:
            workflow_id = bisheng_request.workflow_id or config.BISHENG_DEFAULT_WORKFLOW_ID
            
            # 获取已有的会话信息（用于多轮对话）
            session_info = None
            if dify_request.conversation_id:
                session_info = session_manager.get_session_info(dify_request.conversation_id)
            
            session_id = session_info.get('bisheng_session_id') if session_info else None
            input_node_id = session_info.get('input_node_id') if session_info else None
            
            if session_id and input_node_id:
                logger.info(f"Continuing conversation: {dify_request.conversation_id}")
            else:
                logger.info(f"Starting new conversation for user: {dify_request.user}")
            
            # 提取额外的输入数据（如文件）
            extra_input = None
            if bisheng_request.input:
                # 从 input 中提取第一个节点的数据（排除 user_input）
                for node_id, node_data in bisheng_request.input.items():
                    if isinstance(node_data, dict):
                        extra_input = {k: v for k, v in node_data.items() if k != 'user_input'}
                        if extra_input:
                            logger.info(f"Extra input for Bisheng: {extra_input}")
                        break
            
            # 使用两阶段调用 Bisheng API（支持多轮对话）
            bisheng_events = bisheng_client.invoke_workflow_two_phase(
                workflow_id=workflow_id,
                user_input=dify_request.query,
                stream=True,
                session_id=session_id,
                input_node_id=input_node_id,
                extra_input=extra_input
            )
            
            # 转换并输出事件，同时捕获会话信息
            for sse_line in response_transformer.transform_streaming_response(
                bisheng_events,
                conversation_id=dify_request.conversation_id,
                user=dify_request.user,
                session_manager=session_manager,
                workflow_id=workflow_id
            ):
                yield sse_line
                
        except SessionExpiredError as e:
            logger.warning(f"Session expired: {e}")
            yield format_streaming_error(e)
        except Exception as e:
            logger.exception(f"Streaming error: {e}")
            yield format_streaming_error(e)
    
    return Response(
        generate(),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'X-Accel-Buffering': 'no'  # 禁用 nginx 缓冲
        }
    )


def _handle_blocking_response(
    bisheng_request: BishengInvokeRequest,
    dify_request: DifyChatRequest
) -> Response:
    """处理阻塞响应（使用两阶段调用，支持多轮对话）"""
    from app.config import config
    
    try:
        workflow_id = bisheng_request.workflow_id or config.BISHENG_DEFAULT_WORKFLOW_ID
        
        # 获取已有的会话信息（用于多轮对话）
        session_info = None
        if dify_request.conversation_id:
            session_info = session_manager.get_session_info(dify_request.conversation_id)
        
        session_id = session_info.get('bisheng_session_id') if session_info else None
        input_node_id = session_info.get('input_node_id') if session_info else None
        
        if session_id and input_node_id:
            logger.info(f"Continuing conversation: {dify_request.conversation_id}")
        else:
            logger.info(f"Starting new conversation for user: {dify_request.user}")
        
        # 提取额外的输入数据（如文件）
        extra_input = None
        if bisheng_request.input:
            # 从 input 中提取第一个节点的数据（排除 user_input）
            for node_id, node_data in bisheng_request.input.items():
                if isinstance(node_data, dict):
                    extra_input = {k: v for k, v in node_data.items() if k != 'user_input'}
                    if extra_input:
                        logger.info(f"Extra input for Bisheng: {extra_input}")
                    break
        
        # 使用两阶段调用 Bisheng API（非流式，支持多轮对话）
        bisheng_response = bisheng_client.invoke_workflow_two_phase_blocking(
            workflow_id=workflow_id,
            user_input=dify_request.query,
            session_id=session_id,
            input_node_id=input_node_id,
            extra_input=extra_input
        )
        
        # 转换响应，同时保存会话信息
        dify_response = response_transformer.transform_blocking_response(
            bisheng_response,
            conversation_id=dify_request.conversation_id,
            user=dify_request.user,
            session_manager=session_manager,
            workflow_id=workflow_id
        )
        
        return jsonify(dify_response.model_dump())
        
    except SessionExpiredError as e:
        logger.warning(f"Session expired: {e}")
        return create_error_response(
            code='conversation_expired',
            message=str(e),
            status=410,
            details={'conversation_id': dify_request.conversation_id}
        )
    except Exception as e:
        logger.exception(f"Blocking response error: {e}")
        return create_error_response(
            code='internal_error',
            message=str(e),
            status=500
        )


@api_v1.route('/chat-messages/<task_id>/stop', methods=['POST'])
def stop_chat_message(task_id: str):
    """
    停止响应
    
    Dify API: POST /v1/chat-messages/:task_id/stop
    
    Request Body:
    {
        "user": "用户标识"
    }
    """
    try:
        data = request.get_json() or {}
        user = data.get('user', '')
        
        logger.info(f"Stop request for task: {task_id}, user: {user}")
        
        # 构建停止请求
        dify_stop_request = DifyStopRequest(user=user)
        
        # 转换为 Bisheng 请求
        bisheng_stop_request = request_transformer.transform_stop_request(
            task_id=task_id,
            dify_request=dify_stop_request
        )
        
        if not bisheng_stop_request:
            return create_error_response(
                code='task_not_found',
                message=f'Cannot find session for task_id: {task_id}',
                status=404,
                details={'task_id': task_id}
            )
        
        # 调用 Bisheng 停止 API
        result = bisheng_client.stop_workflow(bisheng_stop_request)
        
        # 检查结果
        if result.get('code', 200) == 200:
            return jsonify({'result': 'success'})
        else:
            return create_error_response(
                code='stop_failed',
                message=result.get('message', 'Unknown error'),
                status=500
            )
            
    except Exception as e:
        logger.exception(f"Stop chat message error: {e}")
        return create_error_response(
            code='internal_error',
            message=str(e),
            status=500
        )
