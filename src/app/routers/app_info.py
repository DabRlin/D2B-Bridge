# -*- coding: utf-8 -*-
"""
应用信息相关路由
对应 Dify API:
- GET /info
- GET /parameters
- GET /meta
"""
from flask import jsonify
from loguru import logger

from app.routers import api_v1
from app.config import config


@api_v1.route('/info', methods=['GET'])
def get_app_info():
    """
    获取应用基本信息
    
    Dify API: GET /v1/info
    """
    try:
        logger.info("Get app info")
        
        # 返回基本信息
        # TODO: 如果需要从 Bisheng 获取工作流信息，可以扩展
        
        return jsonify({
            'name': 'Dify to Bisheng Proxy',
            'description': 'API proxy service for Dify to Bisheng migration',
            'tags': ['proxy', 'bisheng', 'dify']
        })
        
    except Exception as e:
        logger.exception(f"Get app info error: {e}")
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@api_v1.route('/parameters', methods=['GET'])
def get_parameters():
    """
    获取应用参数
    
    Dify API: GET /v1/parameters
    """
    try:
        logger.info("Get app parameters")
        
        # 返回默认参数配置
        # TODO: 可以根据 Bisheng 工作流配置动态生成
        
        return jsonify({
            'opening_statement': '',
            'suggested_questions': [],
            'suggested_questions_after_answer': {
                'enabled': False
            },
            'speech_to_text': {
                'enabled': False
            },
            'retriever_resource': {
                'enabled': False
            },
            'annotation_reply': {
                'enabled': False
            },
            'user_input_form': [],
            'file_upload': {
                'image': {
                    'enabled': False,
                    'number_limits': 3,
                    'transfer_methods': ['local_file', 'remote_url']
                }
            },
            'system_parameters': {
                'file_size_limit': 15,
                'image_file_size_limit': 10,
                'audio_file_size_limit': 50,
                'video_file_size_limit': 100
            }
        })
        
    except Exception as e:
        logger.exception(f"Get parameters error: {e}")
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@api_v1.route('/meta', methods=['GET'])
def get_meta():
    """
    获取应用 Meta 信息
    
    Dify API: GET /v1/meta
    """
    try:
        logger.info("Get app meta")
        
        return jsonify({
            'tool_icons': {}
        })
        
    except Exception as e:
        logger.exception(f"Get meta error: {e}")
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500
