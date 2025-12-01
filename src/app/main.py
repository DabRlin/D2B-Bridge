# -*- coding: utf-8 -*-
"""
Dify to Bisheng API 中转转化服务
Flask 应用入口
"""
import sys
from flask import Flask, jsonify
from flask_cors import CORS
from loguru import logger

from app.config import config
from app.routers import api_v1
from app.utils.error_handlers import register_error_handlers


def create_app() -> Flask:
    """创建 Flask 应用"""
    
    # 配置日志
    logger.remove()
    logger.add(
        sys.stdout,
        level=config.LOG_LEVEL,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
    )
    
    # 创建 Flask 应用
    app = Flask(__name__)
    
    # 启用 CORS
    CORS(app)
    
    # 注册蓝图
    app.register_blueprint(api_v1)
    
    # 注册全局错误处理器
    register_error_handlers(app)
    
    # 健康检查端点
    @app.route('/health', methods=['GET'])
    def health_check():
        return jsonify({
            'status': 'healthy',
            'service': 'dify-bisheng-proxy'
        })
    
    # 根路径
    @app.route('/', methods=['GET'])
    def index():
        return jsonify({
            'service': 'Dify to Bisheng API Proxy',
            'version': '0.1.0',
            'endpoints': {
                'chat': '/v1/chat-messages',
                'stop': '/v1/chat-messages/<task_id>/stop',
                'files_upload': '/v1/files/upload',
                'conversations': '/v1/conversations',
                'messages': '/v1/messages',
                'info': '/v1/info',
                'parameters': '/v1/parameters',
                'meta': '/v1/meta',
                'health': '/health'
            }
        })
    
    logger.info(f"Flask app created, debug={config.DEBUG}")
    
    return app


# 创建应用实例
app = create_app()


if __name__ == '__main__':
    # 开发模式运行
    logger.info(f"Starting server on {config.SERVER_HOST}:{config.SERVER_PORT}")
    app.run(
        host=config.SERVER_HOST,
        port=config.SERVER_PORT,
        debug=config.DEBUG
    )
