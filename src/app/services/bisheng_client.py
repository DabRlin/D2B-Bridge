# -*- coding: utf-8 -*-
"""
Bisheng API 客户端
负责与 Bisheng 平台进行通信

Bisheng 工作流调用是两阶段模式：
1. 第一次调用：启动工作流，返回 input 事件（等待用户输入）
2. 第二次调用：带上 session_id 和 input，继续执行工作流
"""
import json
import time
from typing import Generator, Dict, Any, Optional, Tuple
import requests
from loguru import logger

from app.config import config
from app.models.bisheng_models import BishengInvokeRequest, BishengStopRequest
from app.utils.exceptions import (
    BishengConnectionError,
    BishengTimeoutError,
    BishengWorkflowError,
    WorkflowNotFoundError,
    InputNodeNotFoundError
)


class BishengClient:
    """Bisheng API 客户端"""
    
    # 重试配置
    MAX_RETRIES = 3
    RETRY_DELAY = 1  # 秒
    RETRY_BACKOFF = 2  # 退避倍数
    
    def __init__(self, base_url: str = None, token: str = None):
        self.base_url = (base_url or config.BISHENG_BASE_URL).rstrip('/')
        self.token = token or config.BISHENG_API_TOKEN
        self.timeout = config.REQUEST_TIMEOUT
        
    def _get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        headers = {
            'Content-Type': 'application/json',
        }
        # Token 可选，/api/v2/workflow 接口无需认证
        if self.token:
            headers['Authorization'] = f'Bearer {self.token}'
        return headers
    
    def _execute_phase1(self, url: str, workflow_id: str, session_id: str = None) -> Dict[str, Any]:
        """
        阶段1：启动工作流，获取 session_id 和 input_node_id
        
        Returns:
            包含 session_id, input_node_id, events 的字典
        """
        phase1_payload = {
            'workflow_id': workflow_id,
            'stream': False,  # 第一阶段用非流式，方便解析
        }
        if session_id:
            phase1_payload['session_id'] = session_id
            
        logger.info(f"Bisheng Phase 1: Starting workflow {workflow_id}")
        logger.debug(f"Phase 1 payload: {phase1_payload}")
        
        try:
            result1 = self._request_with_retry(
                url=url,
                payload=phase1_payload,
                operation="Phase 1"
            )
            logger.debug(f"Phase 1 response: {result1}")
        except BishengConnectionError as e:
            logger.error(f"Bisheng Phase 1 connection error: {e}")
            return {'error': str(e), 'error_type': 'connection', 'session_id': '', 'input_node_id': None, 'events': []}
        except BishengTimeoutError as e:
            logger.error(f"Bisheng Phase 1 timeout: {e}")
            return {'error': str(e), 'error_type': 'timeout', 'session_id': '', 'input_node_id': None, 'events': []}
        except BishengWorkflowError as e:
            logger.error(f"Bisheng Phase 1 workflow error: {e}")
            return {'error': str(e), 'error_type': 'workflow', 'session_id': '', 'input_node_id': None, 'events': []}
        
        # 解析阶段1响应
        data = result1.get('data', result1)
        new_session_id = data.get('session_id', '')
        events = data.get('events', [])
        
        # 查找 input 事件，获取输入节点 ID
        input_node_id = None
        for event in events:
            if event.get('event') == 'input':
                input_node_id = event.get('node_id')
                logger.info(f"Found input node: {input_node_id}")
                break
        
        return {
            'session_id': new_session_id,
            'input_node_id': input_node_id,
            'events': events,
            'raw_response': result1
        }
    
    def invoke_workflow_two_phase(
        self,
        workflow_id: str,
        user_input: str,
        stream: bool = True,
        session_id: str = None,
        input_node_id: str = None,
        extra_input: Dict[str, Any] = None
    ) -> Generator[Dict[str, Any], None, None]:
        """
        两阶段调用工作流 - 流式模式
        
        Args:
            workflow_id: 工作流 ID
            user_input: 用户输入文本
            stream: 是否流式返回（此方法始终返回生成器）
            session_id: 会话 ID（用于继续对话）
            input_node_id: 输入节点 ID（用于多轮对话，跳过阶段1）
            extra_input: 额外的输入数据（如 dialog_files_content）
            
        Yields:
            事件字典
        """
        url = f'{self.base_url}/api/v2/workflow/invoke'
        
        # 构建输入数据
        input_data = {'user_input': user_input}
        if extra_input:
            input_data.update(extra_input)
        
        # 如果已有 session_id 和 input_node_id，直接提交输入（继续对话）
        if session_id and input_node_id:
            logger.info(f"Bisheng Continue: Submitting input to {input_node_id} with session {session_id[:20]}...")
            payload = {
                'workflow_id': workflow_id,
                'session_id': session_id,
                'stream': stream,
                'input': {
                    input_node_id: input_data
                }
            }
            logger.debug(f"Continue payload: {payload}")
            
            for event in self._invoke_stream(url, payload):
                yield event
            return
        
        # 新会话：执行两阶段调用
        # 阶段1
        phase1_result = self._execute_phase1(url, workflow_id, session_id)
        
        if 'error' in phase1_result:
            yield {'session_id': '', 'data': {'event': 'error', 'code': 500, 'message': phase1_result['error']}}
            return
        
        new_session_id = phase1_result['session_id']
        new_input_node_id = phase1_result['input_node_id']
        events = phase1_result['events']
        
        if not new_input_node_id:
            logger.warning("No input event found, workflow may not require input")
            for event in events:
                yield {'session_id': new_session_id, 'data': event}
            return
        
        # 阶段2：提交用户输入，继续执行工作流
        phase2_payload = {
            'workflow_id': workflow_id,
            'session_id': new_session_id,
            'stream': stream,
            'input': {
                new_input_node_id: input_data
            }
        }
        
        logger.info(f"Bisheng Phase 2: Submitting input to {new_input_node_id}")
        logger.debug(f"Phase 2 payload: {phase2_payload}")
        
        # 流式返回阶段2的结果
        for event in self._invoke_stream(url, phase2_payload):
            yield event
    
    def invoke_workflow_two_phase_blocking(
        self,
        workflow_id: str,
        user_input: str,
        session_id: str = None,
        input_node_id: str = None,
        extra_input: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        两阶段调用工作流 - 阻塞模式
        
        Args:
            workflow_id: 工作流 ID
            user_input: 用户输入文本
            session_id: 会话 ID（用于继续对话）
            input_node_id: 输入节点 ID（用于多轮对话，跳过阶段1）
            extra_input: 额外的输入数据（如 dialog_files_content）
            
        Returns:
            完整响应字典
        """
        url = f'{self.base_url}/api/v2/workflow/invoke'
        
        # 构建输入数据
        input_data = {'user_input': user_input}
        if extra_input:
            input_data.update(extra_input)
        
        # 如果已有 session_id 和 input_node_id，直接提交输入（继续对话）
        if session_id and input_node_id:
            logger.info(f"Bisheng Continue: Submitting input to {input_node_id} with session {session_id[:20]}...")
            payload = {
                'workflow_id': workflow_id,
                'session_id': session_id,
                'stream': False,
                'input': {
                    input_node_id: input_data
                }
            }
            logger.debug(f"Continue payload: {payload}")
            return self._invoke_blocking(url, payload)
        
        # 新会话：执行两阶段调用
        # 阶段1
        phase1_result = self._execute_phase1(url, workflow_id, session_id)
        
        if 'error' in phase1_result:
            return {'code': 500, 'message': phase1_result['error']}
        
        new_session_id = phase1_result['session_id']
        new_input_node_id = phase1_result['input_node_id']
        
        if not new_input_node_id:
            logger.warning("No input event found, workflow may not require input")
            return phase1_result['raw_response']
        
        # 阶段2：提交用户输入，继续执行工作流
        phase2_payload = {
            'workflow_id': workflow_id,
            'session_id': new_session_id,
            'stream': False,
            'input': {
                new_input_node_id: input_data
            }
        }
        
        logger.info(f"Bisheng Phase 2: Submitting input to {new_input_node_id}")
        logger.debug(f"Phase 2 payload: {phase2_payload}")
        
        return self._invoke_blocking(url, phase2_payload)
    
    def invoke_workflow(
        self, 
        request: BishengInvokeRequest,
        stream: bool = True
    ) -> Generator[Dict[str, Any], None, None] | Dict[str, Any]:
        """
        调用工作流（原始单次调用，保留用于特殊场景）
        
        Args:
            request: Bisheng 调用请求
            stream: 是否流式返回
            
        Yields/Returns:
            流式模式: 逐个返回事件字典
            阻塞模式: 返回完整响应字典
        """
        url = f'{self.base_url}/api/v2/workflow/invoke'
        
        payload = {
            'workflow_id': request.workflow_id,
            'stream': stream,
        }
        
        if request.session_id:
            payload['session_id'] = request.session_id
        if request.message_id is not None:
            payload['message_id'] = request.message_id
        if request.input:
            payload['input'] = request.input
            
        logger.debug(f"Bisheng invoke request: {url}, payload: {payload}")
        
        if stream:
            return self._invoke_stream(url, payload)
        else:
            return self._invoke_blocking(url, payload)
    
    def _invoke_stream(
        self, 
        url: str, 
        payload: Dict[str, Any]
    ) -> Generator[Dict[str, Any], None, None]:
        """流式调用"""
        try:
            with requests.post(
                url,
                headers=self._get_headers(),
                json=payload,
                stream=True,
                timeout=self.timeout
            ) as response:
                # 检查 HTTP 状态码
                if response.status_code == 404:
                    workflow_id = payload.get('workflow_id', 'unknown')
                    yield {
                        'event': 'error',
                        'code': 'workflow_not_found',
                        'message': f'Workflow not found: {workflow_id}'
                    }
                    return
                
                response.raise_for_status()
                
                for line in response.iter_lines():
                    if line:
                        line_str = line.decode('utf-8')
                        if line_str.startswith('data:'):
                            data_str = line_str[5:].strip()
                            if data_str:
                                try:
                                    event_data = json.loads(data_str)
                                    # 检查是否是错误事件
                                    data = event_data.get('data', event_data)
                                    if data.get('event') == 'error' or data.get('code', 200) != 200:
                                        logger.error(f"Bisheng error event: {event_data}")
                                    else:
                                        logger.debug(f"Bisheng event: {data.get('event', 'unknown')}")
                                    yield event_data
                                except json.JSONDecodeError as e:
                                    logger.warning(f"Failed to parse event: {data_str}, error: {e}")
        
        except requests.exceptions.ConnectionError as e:
            logger.error(f"Bisheng connection error: {e}")
            yield {
                'event': 'error',
                'code': 'connection_error',
                'message': f'Failed to connect to Bisheng service: {str(e)}'
            }
        except requests.exceptions.Timeout as e:
            logger.error(f"Bisheng timeout error: {e}")
            yield {
                'event': 'error',
                'code': 'timeout',
                'message': f'Bisheng request timeout after {self.timeout}s'
            }
        except requests.exceptions.RequestException as e:
            logger.error(f"Bisheng invoke stream error: {e}")
            yield {
                'event': 'error',
                'code': 'request_error',
                'message': str(e)
            }
    
    def _invoke_blocking(self, url: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """阻塞调用"""
        try:
            logger.info(f"Bisheng blocking request: {url}")
            logger.debug(f"Payload: {payload}")
            return self._request_with_retry(url, payload, operation="blocking invoke")
            
        except BishengConnectionError as e:
            logger.error(f"Bisheng connection error: {e}")
            return {
                'code': 503,
                'error_code': 'connection_error',
                'message': str(e)
            }
        except BishengTimeoutError as e:
            logger.error(f"Bisheng timeout error: {e}")
            return {
                'code': 504,
                'error_code': 'timeout',
                'message': str(e)
            }
        except BishengWorkflowError as e:
            logger.error(f"Bisheng workflow error: {e}")
            return {
                'code': 500,
                'error_code': 'workflow_error',
                'message': str(e)
            }
    
    def _request_with_retry(
        self, 
        url: str, 
        payload: Dict[str, Any],
        operation: str = "request"
    ) -> Dict[str, Any]:
        """
        带重试的请求
        
        Args:
            url: 请求 URL
            payload: 请求负载
            operation: 操作名称（用于日志）
            
        Returns:
            响应 JSON
            
        Raises:
            BishengConnectionError: 连接失败
            BishengTimeoutError: 请求超时
            BishengWorkflowError: 工作流执行错误
        """
        last_error = None
        
        for attempt in range(self.MAX_RETRIES):
            try:
                response = requests.post(
                    url,
                    headers=self._get_headers(),
                    json=payload,
                    timeout=self.timeout
                )
                
                # 检查 HTTP 状态码
                if response.status_code == 404:
                    workflow_id = payload.get('workflow_id', 'unknown')
                    raise WorkflowNotFoundError(workflow_id)
                
                if response.status_code >= 500:
                    # 服务器错误，可以重试
                    raise requests.exceptions.RequestException(
                        f"Server error: {response.status_code}"
                    )
                
                response.raise_for_status()
                result = response.json()
                
                # 检查响应中的错误
                if result.get('code', 200) != 200:
                    error_msg = result.get('message', 'Unknown error')
                    raise BishengWorkflowError(
                        message=error_msg,
                        workflow_id=payload.get('workflow_id'),
                        error_code=result.get('code')
                    )
                
                logger.debug(f"Bisheng {operation} response: {str(result)[:200]}")
                return result
                
            except requests.exceptions.ConnectionError as e:
                last_error = BishengConnectionError(str(e))
                logger.warning(f"Bisheng {operation} connection error (attempt {attempt + 1}/{self.MAX_RETRIES}): {e}")
                
            except requests.exceptions.Timeout as e:
                last_error = BishengTimeoutError(self.timeout)
                logger.warning(f"Bisheng {operation} timeout (attempt {attempt + 1}/{self.MAX_RETRIES}): {e}")
                
            except WorkflowNotFoundError:
                # 工作流不存在，不重试
                raise
                
            except BishengWorkflowError:
                # 工作流错误，不重试
                raise
                
            except requests.exceptions.RequestException as e:
                last_error = BishengWorkflowError(str(e), payload.get('workflow_id'))
                logger.warning(f"Bisheng {operation} error (attempt {attempt + 1}/{self.MAX_RETRIES}): {e}")
            
            # 重试前等待（指数退避）
            if attempt < self.MAX_RETRIES - 1:
                delay = self.RETRY_DELAY * (self.RETRY_BACKOFF ** attempt)
                logger.info(f"Retrying in {delay}s...")
                time.sleep(delay)
        
        # 所有重试都失败
        raise last_error
    
    def stop_workflow(self, request: BishengStopRequest) -> Dict[str, Any]:
        """
        停止工作流
        
        Args:
            request: 停止请求
            
        Returns:
            响应结果
        """
        url = f'{self.base_url}/api/v2/workflow/stop'
        
        payload = {
            'workflow_id': request.workflow_id,
            'session_id': request.session_id,
        }
        
        logger.debug(f"Bisheng stop request: {url}, payload: {payload}")
        
        try:
            response = requests.post(
                url,
                headers=self._get_headers(),
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            result = response.json()
            logger.debug(f"Bisheng stop response: {result}")
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Bisheng stop error: {e}")
            return {
                'code': 500,
                'message': str(e)
            }


# 全局客户端实例
bisheng_client = BishengClient()
