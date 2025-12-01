# -*- coding: utf-8 -*-
"""
Dify API 数据模型
基于 Dify API 文档定义
"""
from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel, Field


class DifyFileItem(BaseModel):
    """Dify 文件项"""
    type: Literal['image', 'document', 'audio', 'video', 'custom']
    transfer_method: Literal['remote_url', 'local_file']
    url: Optional[str] = None
    upload_file_id: Optional[str] = None


class DifyChatRequest(BaseModel):
    """Dify 发送对话消息请求"""
    inputs: Dict[str, Any] = Field(default_factory=dict, description="输入变量")
    query: str = Field(..., description="用户问题")
    response_mode: Literal['blocking', 'streaming'] = Field(default='streaming', description="响应模式")
    conversation_id: Optional[str] = Field(default=None, description="会话ID")
    user: str = Field(..., description="用户标识")
    files: Optional[List[DifyFileItem]] = Field(default=None, description="文件列表")
    auto_generate_name: bool = Field(default=True, description="自动生成会话名称")


class DifyUsage(BaseModel):
    """Token 使用量"""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class DifyRetrieverResource(BaseModel):
    """引用资源"""
    position: int
    dataset_id: str
    dataset_name: str
    document_id: str
    document_name: str
    segment_id: str
    score: float
    content: str


class DifyMetadata(BaseModel):
    """响应元数据"""
    usage: DifyUsage = Field(default_factory=DifyUsage)
    retriever_resources: List[DifyRetrieverResource] = Field(default_factory=list)


class DifyChatResponse(BaseModel):
    """Dify 阻塞模式响应"""
    event: str = "message"
    message_id: str
    conversation_id: str
    mode: str = "chat"
    answer: str
    metadata: DifyMetadata = Field(default_factory=DifyMetadata)
    created_at: int


class DifyStreamEvent(BaseModel):
    """Dify 流式事件基类"""
    event: str
    task_id: Optional[str] = None
    message_id: Optional[str] = None
    conversation_id: Optional[str] = None
    
    class Config:
        extra = 'allow'


class DifyMessageEvent(DifyStreamEvent):
    """message 事件 - 流式文本输出"""
    event: str = "message"
    answer: str = ""
    created_at: int = 0


class DifyMessageEndEvent(DifyStreamEvent):
    """message_end 事件 - 消息结束"""
    event: str = "message_end"
    metadata: DifyMetadata = Field(default_factory=DifyMetadata)


class DifyWorkflowStartedEvent(DifyStreamEvent):
    """workflow_started 事件"""
    event: str = "workflow_started"
    workflow_run_id: str = ""
    data: Dict[str, Any] = Field(default_factory=dict)


class DifyWorkflowFinishedEvent(DifyStreamEvent):
    """workflow_finished 事件"""
    event: str = "workflow_finished"
    workflow_run_id: str = ""
    data: Dict[str, Any] = Field(default_factory=dict)


class DifyErrorEvent(DifyStreamEvent):
    """error 事件"""
    event: str = "error"
    status: int = 500
    code: str = ""
    message: str = ""


class DifyStopRequest(BaseModel):
    """停止响应请求"""
    user: str = Field(..., description="用户标识")


class DifyFeedbackRequest(BaseModel):
    """消息反馈请求"""
    rating: Literal['like', 'dislike', None] = Field(..., description="评价")
    user: str = Field(..., description="用户标识")
    content: Optional[str] = Field(default=None, description="反馈内容")
