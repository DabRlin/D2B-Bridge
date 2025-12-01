# -*- coding: utf-8 -*-
"""
配置管理模块
"""
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


class Config:
    """应用配置"""
    
    # 服务配置
    SERVER_HOST = os.getenv('SERVER_HOST', '0.0.0.0')
    SERVER_PORT = int(os.getenv('SERVER_PORT', 8000))
    DEBUG = os.getenv('DEBUG_MODE', 'false').lower() == 'true'
    
    # 日志配置
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    
    # Bisheng 配置
    BISHENG_BASE_URL = os.getenv('BISHENG_BASE_URL', 'https://bisheng.dataelem.com')
    BISHENG_API_TOKEN = os.getenv('BISHENG_API_TOKEN', '')
    BISHENG_DEFAULT_WORKFLOW_ID = os.getenv('BISHENG_DEFAULT_WORKFLOW_ID', '')
    
    # 请求配置
    REQUEST_TIMEOUT = int(os.getenv('REQUEST_TIMEOUT', 60))
    SSE_HEARTBEAT_INTERVAL = int(os.getenv('SSE_HEARTBEAT_INTERVAL', 10))
    
    # 会话配置
    SESSION_STORAGE = os.getenv('SESSION_STORAGE', 'memory')
    SESSION_EXPIRE_SECONDS = int(os.getenv('SESSION_EXPIRE_SECONDS', 86400))
    
    @classmethod
    def validate(cls):
        """验证必要配置"""
        errors = []
        if not cls.BISHENG_BASE_URL:
            errors.append('BISHENG_BASE_URL is required')
        # BISHENG_API_TOKEN 可选，/api/v2/workflow 接口无需认证
        if not cls.BISHENG_DEFAULT_WORKFLOW_ID:
            errors.append('BISHENG_DEFAULT_WORKFLOW_ID is required')
        
        if errors:
            raise ValueError(f"Configuration errors: {', '.join(errors)}")


config = Config()
