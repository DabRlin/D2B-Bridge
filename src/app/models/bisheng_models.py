# -*- coding: utf-8 -*-
"""
Bisheng API 数据模型
基于 Bisheng API 文档定义
"""
from typing import Optional, Dict, Any, List, Literal
from pydantic import BaseModel, Field


class BishengInvokeRequest(BaseModel):
    """Bisheng 工作流调用请求"""
    workflow_id: str = Field(..., description="工作流ID")
    session_id: Optional[str] = Field(default=None, description="会话ID")
    message_id: Optional[int] = Field(default=None, description="消息ID")
    input: Optional[Dict[str, Any]] = Field(default=None, description="用户输入", alias="input")
    stream: bool = Field(default=True, description="是否流式调用")
    
    class Config:
        populate_by_name = True


class BishengStopRequest(BaseModel):
    """Bisheng 停止工作流请求"""
    workflow_id: str = Field(..., description="工作流ID")
    session_id: str = Field(..., description="会话ID")


class BishengOutputSchema(BaseModel):
    """Bisheng 输出结构"""
    message: Optional[str] = None
    # 其他可能的字段
    class Config:
        extra = 'allow'


class BishengStreamEvent(BaseModel):
    """Bisheng 流式事件"""
    event: str = Field(..., description="事件类型")
    node_id: Optional[str] = Field(default=None, description="节点ID")
    status: Optional[str] = Field(default=None, description="状态: stream/end")
    output_schema: Optional[Dict[str, Any]] = Field(default=None, description="输出内容")
    
    # close 事件特有字段
    code: Optional[int] = Field(default=None, description="状态码")
    message: Optional[str] = Field(default=None, description="消息")
    
    class Config:
        extra = 'allow'


class BishengGuideWordEvent(BaseModel):
    """开场白事件"""
    event: str = "guide_word"
    guide_word: str = ""


class BishengGuideQuestionEvent(BaseModel):
    """引导问题事件"""
    event: str = "guide_question"
    guide_question: List[str] = Field(default_factory=list)


class BishengInputSchemaEvent(BaseModel):
    """输入等待事件"""
    event: str = "input_schema"
    node_id: str = ""
    input_schema: Dict[str, Any] = Field(default_factory=dict)


class BishengStreamMsgEvent(BaseModel):
    """流式消息事件"""
    event: str = "stream_msg"
    node_id: str = ""
    status: Literal['stream', 'end'] = "stream"
    output_schema: BishengOutputSchema = Field(default_factory=BishengOutputSchema)


class BishengCloseEvent(BaseModel):
    """关闭事件"""
    event: str = "close"
    code: int = 200
    message: str = ""


class BishengWorkflowResponse(BaseModel):
    """Bisheng 非流式响应"""
    session_id: str
    events: List[Dict[str, Any]] = Field(default_factory=list)
