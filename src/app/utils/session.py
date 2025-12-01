# -*- coding: utf-8 -*-
"""
会话管理模块
维护 Dify conversation_id 与 Bisheng session_id 的映射关系
"""
import time
from typing import Optional, Dict, Any, Tuple
from threading import Lock
from loguru import logger

from app.config import config
from app.utils.exceptions import SessionNotFoundError, SessionExpiredError


class SessionManager:
    """
    会话管理器
    
    存储结构:
    {
        "dify_conversation_id": {
            "bisheng_session_id": "xxx",
            "workflow_id": "xxx",
            "input_node_id": "xxx",  # 用于多轮对话
            "created_at": timestamp,
            "last_active": timestamp,
            "task_id": "xxx"  # 用于停止任务
        }
    }
    """
    
    def __init__(self, expire_seconds: int = None):
        self._storage: Dict[str, Dict[str, Any]] = {}
        self._lock = Lock()
        self._expire_seconds = expire_seconds or config.SESSION_EXPIRE_SECONDS
        
        # 反向映射: bisheng_session_id -> dify_conversation_id
        self._reverse_mapping: Dict[str, str] = {}
        
        # task_id 映射: task_id -> dify_conversation_id
        self._task_mapping: Dict[str, str] = {}
    
    def get_bisheng_session(self, conversation_id: str) -> Optional[str]:
        """
        根据 Dify conversation_id 获取 Bisheng session_id
        
        Args:
            conversation_id: Dify 会话 ID
            
        Returns:
            Bisheng session_id，如果不存在则返回 None
        """
        with self._lock:
            session_info = self._storage.get(conversation_id)
            if session_info:
                # 检查是否过期
                if self._is_expired(session_info):
                    self._remove_session(conversation_id)
                    return None
                # 更新最后活跃时间
                session_info['last_active'] = time.time()
                return session_info.get('bisheng_session_id')
            return None
    
    def get_session_info(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """
        获取完整的会话信息（包含 session_id 和 input_node_id）
        
        Args:
            conversation_id: Dify 会话 ID
            
        Returns:
            会话信息字典，包含 bisheng_session_id, input_node_id 等
        """
        with self._lock:
            session_info = self._storage.get(conversation_id)
            if session_info:
                # 检查是否过期
                if self._is_expired(session_info):
                    self._remove_session(conversation_id)
                    return None
                # 更新最后活跃时间
                session_info['last_active'] = time.time()
                return session_info.copy()
            return None
    
    def get_session_info_or_raise(
        self, 
        conversation_id: str,
        check_expired: bool = True
    ) -> Dict[str, Any]:
        """
        获取会话信息，不存在或过期则抛出异常
        
        Args:
            conversation_id: Dify 会话 ID
            check_expired: 是否检查过期
            
        Returns:
            会话信息字典
            
        Raises:
            SessionNotFoundError: 会话不存在
            SessionExpiredError: 会话已过期
        """
        with self._lock:
            session_info = self._storage.get(conversation_id)
            
            if not session_info:
                raise SessionNotFoundError(conversation_id)
            
            if check_expired and self._is_expired(session_info):
                self._remove_session(conversation_id)
                raise SessionExpiredError(conversation_id)
            
            # 更新最后活跃时间
            session_info['last_active'] = time.time()
            return session_info.copy()
    
    def get_conversation_id(self, session_id: str) -> Optional[str]:
        """
        根据 Bisheng session_id 获取 Dify conversation_id
        
        Args:
            session_id: Bisheng 会话 ID
            
        Returns:
            Dify conversation_id，如果不存在则返回 None
        """
        with self._lock:
            return self._reverse_mapping.get(session_id)
    
    def get_session_by_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        """
        根据 task_id 获取会话信息
        
        Args:
            task_id: 任务 ID
            
        Returns:
            会话信息字典
        """
        with self._lock:
            conversation_id = self._task_mapping.get(task_id)
            if conversation_id:
                return self._storage.get(conversation_id)
            return None
    
    def create_mapping(
        self, 
        conversation_id: str, 
        session_id: str,
        workflow_id: str = None,
        task_id: str = None,
        input_node_id: str = None
    ):
        """
        创建会话映射
        
        Args:
            conversation_id: Dify 会话 ID
            session_id: Bisheng 会话 ID
            workflow_id: 工作流 ID
            task_id: 任务 ID
            input_node_id: 输入节点 ID（用于多轮对话）
        """
        with self._lock:
            now = time.time()
            
            # 如果已存在，更新
            if conversation_id in self._storage:
                session_info = self._storage[conversation_id]
                old_session_id = session_info.get('bisheng_session_id')
                if old_session_id and old_session_id != session_id:
                    # 移除旧的反向映射
                    self._reverse_mapping.pop(old_session_id, None)
                
                session_info['bisheng_session_id'] = session_id
                session_info['last_active'] = now
                if workflow_id:
                    session_info['workflow_id'] = workflow_id
                if input_node_id:
                    session_info['input_node_id'] = input_node_id
                if task_id:
                    old_task_id = session_info.get('task_id')
                    if old_task_id:
                        self._task_mapping.pop(old_task_id, None)
                    session_info['task_id'] = task_id
                    self._task_mapping[task_id] = conversation_id
            else:
                # 创建新映射
                self._storage[conversation_id] = {
                    'bisheng_session_id': session_id,
                    'workflow_id': workflow_id or config.BISHENG_DEFAULT_WORKFLOW_ID,
                    'input_node_id': input_node_id,
                    'created_at': now,
                    'last_active': now,
                    'task_id': task_id
                }
                if task_id:
                    self._task_mapping[task_id] = conversation_id
            
            # 更新反向映射
            self._reverse_mapping[session_id] = conversation_id
            
            logger.debug(f"Session mapping created: {conversation_id} -> {session_id}, input_node: {input_node_id}")
    
    def update_task_id(self, conversation_id: str, task_id: str):
        """更新任务 ID"""
        with self._lock:
            if conversation_id in self._storage:
                old_task_id = self._storage[conversation_id].get('task_id')
                if old_task_id:
                    self._task_mapping.pop(old_task_id, None)
                self._storage[conversation_id]['task_id'] = task_id
                self._task_mapping[task_id] = conversation_id
    
    def update_input_node_id(self, conversation_id: str, input_node_id: str):
        """更新输入节点 ID（用于多轮对话）"""
        with self._lock:
            if conversation_id in self._storage:
                self._storage[conversation_id]['input_node_id'] = input_node_id
                self._storage[conversation_id]['last_active'] = time.time()
                logger.debug(f"Updated input_node_id for {conversation_id}: {input_node_id}")
    
    def remove_session(self, conversation_id: str):
        """移除会话映射"""
        with self._lock:
            self._remove_session(conversation_id)
    
    def _remove_session(self, conversation_id: str):
        """内部移除方法（需要在锁内调用）"""
        session_info = self._storage.pop(conversation_id, None)
        if session_info:
            session_id = session_info.get('bisheng_session_id')
            if session_id:
                self._reverse_mapping.pop(session_id, None)
            task_id = session_info.get('task_id')
            if task_id:
                self._task_mapping.pop(task_id, None)
            logger.debug(f"Session mapping removed: {conversation_id}")
    
    def _is_expired(self, session_info: Dict[str, Any]) -> bool:
        """检查会话是否过期"""
        last_active = session_info.get('last_active', 0)
        return time.time() - last_active > self._expire_seconds
    
    def cleanup_expired(self) -> int:
        """
        清理过期会话
        
        Returns:
            清理的会话数量
        """
        with self._lock:
            expired = [
                cid for cid, info in self._storage.items()
                if self._is_expired(info)
            ]
            for cid in expired:
                self._remove_session(cid)
            if expired:
                logger.info(f"Cleaned up {len(expired)} expired sessions")
            return len(expired)
    
    def get_stats(self) -> Dict[str, Any]:
        """
        获取会话统计信息
        
        Returns:
            统计信息字典
        """
        with self._lock:
            total = len(self._storage)
            expired_count = sum(
                1 for info in self._storage.values()
                if self._is_expired(info)
            )
            return {
                'total_sessions': total,
                'active_sessions': total - expired_count,
                'expired_sessions': expired_count,
                'expire_seconds': self._expire_seconds
            }
    
    def session_exists(self, conversation_id: str) -> bool:
        """
        检查会话是否存在（不检查过期）
        
        Args:
            conversation_id: Dify 会话 ID
            
        Returns:
            是否存在
        """
        with self._lock:
            return conversation_id in self._storage
    
    def get_session_status(self, conversation_id: str) -> Tuple[str, Optional[Dict[str, Any]]]:
        """
        获取会话状态
        
        Args:
            conversation_id: Dify 会话 ID
            
        Returns:
            (状态, 会话信息)
            状态: 'active', 'expired', 'not_found'
        """
        with self._lock:
            session_info = self._storage.get(conversation_id)
            
            if not session_info:
                return ('not_found', None)
            
            if self._is_expired(session_info):
                return ('expired', session_info.copy())
            
            return ('active', session_info.copy())


# 全局会话管理器实例
session_manager = SessionManager()
