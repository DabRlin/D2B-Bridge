# -*- coding: utf-8 -*-
"""
请求转换器
将 Dify 请求格式转换为 Bisheng 请求格式
"""
import uuid
from typing import Dict, Any, Optional, List
from loguru import logger

from app.config import config
from app.models.dify_models import DifyChatRequest, DifyStopRequest, DifyFileItem
from app.models.bisheng_models import BishengInvokeRequest, BishengStopRequest
from app.utils.session import session_manager
from app.services.file_service import file_service


class RequestTransformer:
    """请求转换器"""
    
    def __init__(self, workflow_id: str = None, input_node_id: str = None):
        """
        初始化转换器
        
        Args:
            workflow_id: Bisheng 工作流 ID
            input_node_id: 输入节点 ID（用于构建 input 结构）
        """
        self.workflow_id = workflow_id or config.BISHENG_DEFAULT_WORKFLOW_ID
        self.input_node_id = input_node_id or 'input'  # 默认输入节点 ID
    
    def transform_chat_request(
        self, 
        dify_request: DifyChatRequest,
        workflow_id: str = None
    ) -> BishengInvokeRequest:
        """
        转换对话消息请求
        
        Dify 请求:
        {
            "inputs": {},
            "query": "用户问题",
            "response_mode": "streaming",
            "conversation_id": "会话ID",
            "user": "用户标识",
            "files": []
        }
        
        转换为 Bisheng 请求:
        {
            "workflow_id": "工作流ID",
            "session_id": "会话ID",
            "message_id": null,
            "input": {
                "input_node_id": {
                    "user_input": "用户问题"
                }
            }
        }
        """
        wf_id = workflow_id or self.workflow_id
        
        # 获取或创建 session_id
        session_id = None
        if dify_request.conversation_id:
            # 从映射中获取 bisheng session_id
            session_id = session_manager.get_bisheng_session(dify_request.conversation_id)
        
        # 构建输入结构
        # 注意：这里的结构需要根据实际的 Bisheng 工作流配置调整
        input_data = self._build_input(dify_request)
        
        bisheng_request = BishengInvokeRequest(
            workflow_id=wf_id,
            session_id=session_id,
            message_id=None,
            input=input_data,
            stream=dify_request.response_mode == 'streaming'
        )
        
        logger.debug(f"Transformed chat request: {bisheng_request}")
        return bisheng_request
    
    def _build_input(self, dify_request: DifyChatRequest) -> Dict[str, Any]:
        """
        构建 Bisheng 输入结构
        
        根据 Bisheng API 文档，input 结构为:
        {
            "node_id": {
                "variable_name": "value"
            }
        }
        """
        # 基础输入：用户问题
        input_data = {
            self.input_node_id: {
                'user_input': dify_request.query
            }
        }
        
        # 合并 Dify inputs 中的变量
        if dify_request.inputs:
            for key, value in dify_request.inputs.items():
                if self.input_node_id not in input_data:
                    input_data[self.input_node_id] = {}
                input_data[self.input_node_id][key] = value
        
        # 处理文件上传
        if dify_request.files:
            logger.info(f"Processing {len(dify_request.files)} files")
            file_paths = self._convert_files_to_bisheng(dify_request.files)
            if file_paths:
                input_data[self.input_node_id]['dialog_files_content'] = file_paths
                logger.info(f"Added {len(file_paths)} files to input")
        
        return input_data
    
    def _convert_files_to_bisheng(self, files: List[DifyFileItem]) -> List[str]:
        """
        将 Dify 文件列表转换为 Bisheng 文件路径列表
        
        Dify 文件格式:
        {
            "type": "image",
            "transfer_method": "local_file",
            "upload_file_id": "xxx"
        }
        或
        {
            "type": "image",
            "transfer_method": "remote_url",
            "url": "https://..."
        }
        
        Bisheng 需要的格式:
        ["file_url_1", "file_url_2", ...]
        """
        file_paths = []
        
        for file_item in files:
            try:
                if file_item.transfer_method == 'local_file':
                    # 本地上传的文件，通过 upload_file_id 获取 Bisheng 路径
                    if file_item.upload_file_id:
                        bisheng_path = file_service.get_bisheng_file_path(file_item.upload_file_id)
                        if bisheng_path:
                            file_paths.append(bisheng_path)
                            logger.debug(f"Converted file {file_item.upload_file_id} -> {bisheng_path[:50]}...")
                        else:
                            logger.warning(f"File not found: {file_item.upload_file_id}")
                            
                elif file_item.transfer_method == 'remote_url':
                    # 远程 URL，直接使用
                    if file_item.url:
                        file_paths.append(file_item.url)
                        logger.debug(f"Using remote URL: {file_item.url[:50]}...")
                        
            except Exception as e:
                logger.error(f"Error converting file: {e}")
                
        return file_paths
    
    def transform_stop_request(
        self,
        task_id: str,
        dify_request: DifyStopRequest,
        workflow_id: str = None
    ) -> Optional[BishengStopRequest]:
        """
        转换停止请求
        
        Args:
            task_id: Dify 任务 ID
            dify_request: Dify 停止请求
            workflow_id: 工作流 ID
            
        Returns:
            Bisheng 停止请求，如果找不到会话则返回 None
        """
        if not task_id:
            logger.warning("task_id is empty")
            return None
        
        # 通过 task_id 查找会话信息
        session_info = session_manager.get_session_by_task(task_id)
        
        if session_info:
            # 找到了映射，使用映射中的信息
            session_id = session_info.get('bisheng_session_id')
            wf_id = workflow_id or session_info.get('workflow_id') or self.workflow_id
            logger.info(f"Found session for task_id {task_id}: {session_id[:30] if session_id else 'None'}...")
        else:
            # 没有找到映射，task_id 可能直接就是 session_id（兼容旧逻辑）
            logger.warning(f"No session mapping found for task_id: {task_id}, using task_id as session_id")
            session_id = task_id
            wf_id = workflow_id or self.workflow_id
        
        if not session_id:
            logger.warning(f"Cannot find session for task_id: {task_id}")
            return None
        
        bisheng_request = BishengStopRequest(
            workflow_id=wf_id,
            session_id=session_id
        )
        
        logger.debug(f"Transformed stop request: {bisheng_request}")
        return bisheng_request


# 全局转换器实例
request_transformer = RequestTransformer()
