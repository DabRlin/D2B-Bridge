# -*- coding: utf-8 -*-
"""
路由模块
"""
from flask import Blueprint

# 创建 API v1 蓝图
api_v1 = Blueprint('api_v1', __name__, url_prefix='/v1')

# 导入并注册路由
from app.routers import chat, conversations, messages, app_info, files

__all__ = ['api_v1']
