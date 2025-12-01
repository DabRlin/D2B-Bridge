# -*- coding: utf-8 -*-
"""
响应转换器
将 Bisheng 响应格式转换为 Dify 响应格式
"""
import time
import uuid
import json
from typing import Generator, Dict, Any, List, Optional
from loguru import logger

from app.models.dify_models import (
    DifyChatResponse,
    DifyMetadata,
    DifyUsage,
    DifyMessageEvent,
    DifyMessageEndEvent,
    DifyWorkflowStartedEvent,
    DifyWorkflowFinishedEvent,
    DifyErrorEvent,
)
from app.utils.session import session_manager


class StreamContext:
    """流式响应上下文"""
    
    def __init__(self, conversation_id: str = None, user: str = None, 
                 session_manager=None, workflow_id: str = None):
        self.task_id = uuid.uuid4().hex
        self.message_id = uuid.uuid4().hex
        self.workflow_run_id = uuid.uuid4().hex
        self.conversation_id = conversation_id or uuid.uuid4().hex
        self.user = user
        self.answer_buffer = ""
        self.bisheng_session_id = None
        self.input_node_id = None  # 用于多轮对话
        self.created_at = int(time.time())
        self.is_first_event = True
        self.session_manager = session_manager
        self.workflow_id = workflow_id


class ResponseTransformer:
    """响应转换器"""
    
    def transform_blocking_response(
        self,
        bisheng_response: Dict[str, Any],
        conversation_id: str = None,
        user: str = None,
        session_manager=None,
        workflow_id: str = None
    ) -> DifyChatResponse:
        """
        转换阻塞模式响应
        
        Bisheng 响应:
        {
            "session_id": "xxx",
            "events": [
                {"event": "stream_msg", "output_schema": {"message": "内容"}},
                {"event": "close", "code": 200}
            ]
        }
        
        转换为 Dify 响应:
        {
            "event": "message",
            "message_id": "xxx",
            "conversation_id": "xxx",
            "mode": "chat",
            "answer": "完整回答",
            "metadata": {...},
            "created_at": 1234567890
        }
        """
        session_id = bisheng_response.get('session_id', '')
        events = bisheng_response.get('events', [])
        
        # 如果是直接返回 data 字段的格式
        if 'data' in bisheng_response:
            data = bisheng_response['data']
            session_id = data.get('session_id', session_id)
            events = data.get('events', events)
        
        logger.info(f"Bisheng response - session_id: {session_id}, events count: {len(events)}")
        logger.info(f"Events: {events}")
        
        # 聚合所有消息内容
        answer = ""
        for event in events:
            event_type = event.get('event', '')
            # 支持 stream_msg 和 output_msg 两种事件类型
            if event_type in ['stream_msg', 'output_msg']:
                output = event.get('output_schema', {})
                if isinstance(output, dict):
                    msg = output.get('message', '')
                    if msg:
                        answer += msg
        
        # 提取 input_node_id（用于多轮对话）
        input_node_id = None
        for event in events:
            if event.get('event') == 'input':
                input_node_id = event.get('node_id')
                break
        
        # 生成新的 conversation_id 如果没有提供
        final_conversation_id = conversation_id or uuid.uuid4().hex
        
        # 更新会话映射（无论是新会话还是继续对话都要保存）
        if session_id and session_manager:
            session_manager.create_mapping(
                final_conversation_id, 
                session_id,
                workflow_id=workflow_id,
                input_node_id=input_node_id
            )
            logger.info(f"Saved session mapping: {final_conversation_id} -> {session_id}, input_node: {input_node_id}")
        
        return DifyChatResponse(
            event="message",
            message_id=uuid.uuid4().hex,
            conversation_id=final_conversation_id,
            mode="chat",
            answer=answer,
            metadata=DifyMetadata(
                usage=DifyUsage(prompt_tokens=0, completion_tokens=0, total_tokens=0),
                retriever_resources=[]
            ),
            created_at=int(time.time())
        )
    
    def transform_streaming_response(
        self,
        bisheng_events: Generator[Dict[str, Any], None, None],
        conversation_id: str = None,
        user: str = None,
        session_manager=None,
        workflow_id: str = None
    ) -> Generator[str, None, None]:
        """
        转换流式响应
        
        将 Bisheng SSE 事件流转换为 Dify SSE 事件流
        
        Args:
            bisheng_events: Bisheng 事件生成器
            conversation_id: Dify 会话 ID
            user: 用户标识
            session_manager: 会话管理器（用于保存会话信息）
            workflow_id: 工作流 ID
            
        Yields:
            Dify 格式的 SSE 数据行
        """
        ctx = StreamContext(
            conversation_id=conversation_id, 
            user=user,
            session_manager=session_manager,
            workflow_id=workflow_id
        )
        
        for bisheng_event in bisheng_events:
            dify_events = self._transform_single_event(bisheng_event, ctx)
            for dify_event in dify_events:
                yield self._format_sse(dify_event)
    
    def _transform_single_event(
        self, 
        bisheng_event: Dict[str, Any],
        ctx: StreamContext
    ) -> List[Dict[str, Any]]:
        """
        转换单个 Bisheng 事件为 Dify 事件
        
        可能返回多个事件（如首次响应时需要先发送 workflow_started）
        """
        events = []
        
        # 解析 Bisheng 事件
        # Bisheng 流式响应格式: {"session_id": "xxx", "data": {...}}
        session_id = bisheng_event.get('session_id')
        data = bisheng_event.get('data', bisheng_event)
        
        if session_id:
            ctx.bisheng_session_id = session_id
            logger.debug(f"Got session_id: {session_id[:30]}...")
            
            # 立即保存 task_id 映射，以便停止接口可以使用
            if ctx.session_manager and ctx.conversation_id:
                ctx.session_manager.create_mapping(
                    ctx.conversation_id,
                    session_id,
                    workflow_id=ctx.workflow_id,
                    task_id=ctx.task_id
                )
                logger.debug(f"Saved task_id mapping: {ctx.task_id} -> {session_id[:30]}...")
        
        # 提取 input_node_id（用于多轮对话）
        if data.get('event') == 'input':
            ctx.input_node_id = data.get('node_id')
            logger.info(f"Found input_node_id: {ctx.input_node_id}")
            
            # 保存会话映射（包含 input_node_id）
            if ctx.session_manager and ctx.conversation_id and ctx.bisheng_session_id:
                ctx.session_manager.create_mapping(
                    ctx.conversation_id,
                    ctx.bisheng_session_id,
                    workflow_id=ctx.workflow_id,
                    input_node_id=ctx.input_node_id
                )
                logger.info(f"Saved session: {ctx.conversation_id} -> {ctx.bisheng_session_id[:30]}..., input_node: {ctx.input_node_id}")
        
        event_type = data.get('event', '')
        
        # 首次事件，发送 workflow_started
        if ctx.is_first_event:
            ctx.is_first_event = False
            events.append({
                'event': 'workflow_started',
                'task_id': ctx.task_id,
                'workflow_run_id': ctx.workflow_run_id,
                'data': {
                    'id': ctx.workflow_run_id,
                    'workflow_id': '',
                    'sequence_number': 1,
                    'created_at': ctx.created_at
                }
            })
        
        # 根据事件类型转换
        if event_type == 'guide_word':
            # 开场白 -> 作为首条 message
            guide_word = data.get('guide_word', '')
            if guide_word:
                events.append({
                    'event': 'message',
                    'task_id': ctx.task_id,
                    'message_id': ctx.message_id,
                    'conversation_id': ctx.conversation_id,
                    'answer': guide_word,
                    'created_at': ctx.created_at
                })
                ctx.answer_buffer += guide_word
                
        elif event_type == 'guide_question':
            # 引导问题 -> 暂存，后续在 message_end 中返回
            ctx.suggested_questions = data.get('guide_question', [])
            
        elif event_type in ['stream_msg', 'output_msg']:
            # 支持 stream_msg（普通节点）和 output_msg（助手节点）
            status = data.get('status', '')
            output = data.get('output_schema', {})
            message = output.get('message', '') if isinstance(output, dict) else ''
            
            if status == 'stream' and message:
                # 流式文本输出
                events.append({
                    'event': 'message',
                    'task_id': ctx.task_id,
                    'message_id': ctx.message_id,
                    'conversation_id': ctx.conversation_id,
                    'answer': message,
                    'created_at': int(time.time())
                })
                ctx.answer_buffer += message
                
            elif status == 'end':
                # 消息结束 - 如果有消息内容，先发送消息
                if message:
                    events.append({
                        'event': 'message',
                        'task_id': ctx.task_id,
                        'message_id': ctx.message_id,
                        'conversation_id': ctx.conversation_id,
                        'answer': message,
                        'created_at': int(time.time())
                    })
                    ctx.answer_buffer += message
                
                # 发送消息结束事件
                events.append({
                    'event': 'message_end',
                    'task_id': ctx.task_id,
                    'message_id': ctx.message_id,
                    'conversation_id': ctx.conversation_id,
                    'metadata': {
                        'usage': {
                            'prompt_tokens': 0,
                            'completion_tokens': 0,
                            'total_tokens': 0
                        },
                        'retriever_resources': []
                    }
                })
                
        elif event_type == 'close':
            # 工作流结束
            code = data.get('code', 200)
            status = 'succeeded' if code == 200 else 'failed'
            
            events.append({
                'event': 'workflow_finished',
                'task_id': ctx.task_id,
                'workflow_run_id': ctx.workflow_run_id,
                'data': {
                    'id': ctx.workflow_run_id,
                    'workflow_id': '',
                    'status': status,
                    'outputs': {},
                    'error': data.get('message', '') if code != 200 else None,
                    'elapsed_time': time.time() - ctx.created_at,
                    'total_tokens': 0,
                    'total_steps': 0,
                    'created_at': ctx.created_at,
                    'finished_at': int(time.time())
                }
            })
            
        elif event_type == 'input_schema':
            # 等待用户输入 -> 转换为特殊消息提示
            # 这种情况在 Dify 中没有直接对应，可以作为消息返回
            input_schema = data.get('input_schema', {})
            events.append({
                'event': 'message',
                'task_id': ctx.task_id,
                'message_id': ctx.message_id,
                'conversation_id': ctx.conversation_id,
                'answer': f"[系统提示] 请提供以下输入: {json.dumps(input_schema, ensure_ascii=False)}",
                'created_at': int(time.time())
            })
            
        elif event_type == 'error':
            # 错误事件
            events.append({
                'event': 'error',
                'task_id': ctx.task_id,
                'message_id': ctx.message_id,
                'status': data.get('code', 500),
                'code': str(data.get('code', 'internal_error')),
                'message': data.get('message', 'Unknown error')
            })
        
        return events
    
    def _format_sse(self, event: Dict[str, Any]) -> str:
        """格式化为 SSE 数据行"""
        return f"data: {json.dumps(event, ensure_ascii=False)}\n\n"


# 全局转换器实例
response_transformer = ResponseTransformer()
