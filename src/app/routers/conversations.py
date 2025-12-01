# -*- coding: utf-8 -*-
"""
会话管理相关路由
对应 Dify API:
- GET /conversations
- DELETE /conversations/:conversation_id
- POST /conversations/:conversation_id/name
"""
from flask import request, jsonify
from loguru import logger

from app.routers import api_v1
from app.utils.session import session_manager


@api_v1.route('/conversations', methods=['GET'])
def get_conversations():
    """
    获取会话列表
    
    Dify API: GET /v1/conversations
    
    Query Params:
    - user: 用户标识（必填）
    - last_id: 分页游标
    - limit: 返回数量，默认 20
    - sort_by: 排序字段
    
    注意: Bisheng 可能没有直接对应的接口，这里返回本地缓存的会话
    """
    try:
        user = request.args.get('user')
        if not user:
            return jsonify({'error': 'user is required'}), 400
        
        limit = int(request.args.get('limit', 20))
        
        # TODO: 从 Bisheng 获取会话列表
        # 目前返回空列表，因为 Bisheng API 文档中没有对应接口
        
        logger.info(f"Get conversations for user: {user}")
        
        return jsonify({
            'limit': limit,
            'has_more': False,
            'data': []
        })
        
    except Exception as e:
        logger.exception(f"Get conversations error: {e}")
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@api_v1.route('/conversations/<conversation_id>', methods=['DELETE'])
def delete_conversation(conversation_id: str):
    """
    删除会话
    
    Dify API: DELETE /v1/conversations/:conversation_id
    
    Request Body:
    {
        "user": "用户标识"
    }
    """
    try:
        data = request.get_json() or {}
        user = data.get('user', '')
        
        logger.info(f"Delete conversation: {conversation_id}, user: {user}")
        
        # 从本地会话管理器中移除
        session_manager.remove_session(conversation_id)
        
        # TODO: 如果 Bisheng 有对应的删除接口，也需要调用
        
        return jsonify({'result': 'success'})
        
    except Exception as e:
        logger.exception(f"Delete conversation error: {e}")
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@api_v1.route('/conversations/<conversation_id>/name', methods=['POST'])
def rename_conversation(conversation_id: str):
    """
    会话重命名
    
    Dify API: POST /v1/conversations/:conversation_id/name
    
    Request Body:
    {
        "name": "新名称",
        "auto_generate": false,
        "user": "用户标识"
    }
    """
    try:
        data = request.get_json() or {}
        name = data.get('name', '')
        auto_generate = data.get('auto_generate', False)
        user = data.get('user', '')
        
        logger.info(f"Rename conversation: {conversation_id}, name: {name}, user: {user}")
        
        # TODO: Bisheng 可能没有对应的重命名接口
        # 这里只返回成功，实际名称存储需要额外实现
        
        return jsonify({
            'id': conversation_id,
            'name': name or 'New Conversation',
            'inputs': {},
            'status': 'normal',
            'created_at': 0,
            'updated_at': 0
        })
        
    except Exception as e:
        logger.exception(f"Rename conversation error: {e}")
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500
