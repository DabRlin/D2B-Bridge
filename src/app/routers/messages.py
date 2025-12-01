# -*- coding: utf-8 -*-
"""
消息相关路由
对应 Dify API:
- GET /messages
- POST /messages/:message_id/feedbacks
- GET /messages/:message_id/suggested
"""
from flask import request, jsonify
from loguru import logger

from app.routers import api_v1


@api_v1.route('/messages', methods=['GET'])
def get_messages():
    """
    获取会话历史消息
    
    Dify API: GET /v1/messages
    
    Query Params:
    - conversation_id: 会话 ID（必填）
    - user: 用户标识（必填）
    - first_id: 分页游标
    - limit: 返回数量，默认 20
    """
    try:
        conversation_id = request.args.get('conversation_id')
        user = request.args.get('user')
        
        if not conversation_id:
            return jsonify({'error': 'conversation_id is required'}), 400
        if not user:
            return jsonify({'error': 'user is required'}), 400
        
        limit = int(request.args.get('limit', 20))
        
        logger.info(f"Get messages for conversation: {conversation_id}, user: {user}")
        
        # TODO: 从 Bisheng 获取历史消息
        # 目前返回空列表
        
        return jsonify({
            'limit': limit,
            'has_more': False,
            'data': []
        })
        
    except Exception as e:
        logger.exception(f"Get messages error: {e}")
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@api_v1.route('/messages/<message_id>/feedbacks', methods=['POST'])
def message_feedback(message_id: str):
    """
    消息反馈（点赞/点踩）
    
    Dify API: POST /v1/messages/:message_id/feedbacks
    
    Request Body:
    {
        "rating": "like" | "dislike" | null,
        "user": "用户标识",
        "content": "反馈内容（可选）"
    }
    """
    try:
        data = request.get_json() or {}
        rating = data.get('rating')
        user = data.get('user', '')
        content = data.get('content', '')
        
        logger.info(f"Message feedback: {message_id}, rating: {rating}, user: {user}")
        
        # TODO: 如果 Bisheng 支持反馈功能，需要调用对应 API
        # 目前只返回成功
        
        return jsonify({'result': 'success'})
        
    except Exception as e:
        logger.exception(f"Message feedback error: {e}")
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@api_v1.route('/messages/<message_id>/suggested', methods=['GET'])
def get_suggested_questions(message_id: str):
    """
    获取下一轮建议问题列表
    
    Dify API: GET /v1/messages/:message_id/suggested
    
    Query Params:
    - user: 用户标识（必填）
    """
    try:
        user = request.args.get('user')
        if not user:
            return jsonify({'error': 'user is required'}), 400
        
        logger.info(f"Get suggested questions for message: {message_id}, user: {user}")
        
        # TODO: Bisheng 的 guide_question 事件可以用于此功能
        # 需要在流式响应中缓存 guide_question，然后在这里返回
        # 目前返回空列表
        
        return jsonify({
            'result': 'success',
            'data': []
        })
        
    except Exception as e:
        logger.exception(f"Get suggested questions error: {e}")
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500
