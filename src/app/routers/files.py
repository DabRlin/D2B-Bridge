# -*- coding: utf-8 -*-
"""
文件上传路由
处理 Dify 文件上传请求，转发到 Bisheng
"""
import uuid
from flask import request, jsonify
from loguru import logger

from app.config import config
from app.routers import api_v1
from app.services.file_service import file_service
from app.utils.exceptions import InvalidRequestError, BishengConnectionError


@api_v1.route('/files/upload', methods=['POST'])
def upload_file():
    """
    上传文件接口
    
    Dify 格式:
    - multipart/form-data
    - file: 文件
    - user: 用户标识
    
    返回:
    {
        "id": "upload_file_id",
        "name": "文件名",
        "size": 文件大小,
        "extension": "扩展名",
        "mime_type": "MIME类型",
        "created_by": "用户ID",
        "created_at": 时间戳
    }
    """
    try:
        # 检查是否有文件
        if 'file' not in request.files:
            raise InvalidRequestError("No file provided")
        
        file = request.files['file']
        if file.filename == '':
            raise InvalidRequestError("No file selected")
        
        # 获取用户标识
        user = request.form.get('user', 'anonymous')
        
        logger.info(f"Uploading file: {file.filename}, user: {user}")
        
        # 上传文件到 Bisheng
        result = file_service.upload_file(file, user)
        
        logger.info(f"File uploaded successfully: {result['id']}")
        
        return jsonify(result), 201
        
    except InvalidRequestError as e:
        logger.warning(f"Invalid request: {e.message}")
        return jsonify({
            "code": e.code,
            "message": e.message,
            "status": e.status_code
        }), e.status_code
        
    except BishengConnectionError as e:
        logger.error(f"Bisheng connection error: {e.message}")
        return jsonify({
            "code": e.code,
            "message": e.message,
            "status": e.status_code
        }), e.status_code
        
    except Exception as e:
        logger.exception(f"Upload file error: {e}")
        return jsonify({
            "code": "internal_error",
            "message": str(e),
            "status": 500
        }), 500


@api_v1.route('/files/<file_id>', methods=['GET'])
def get_file_info(file_id: str):
    """
    获取文件信息
    """
    try:
        file_info = file_service.get_file_info(file_id)
        if not file_info:
            return jsonify({
                "code": "not_found",
                "message": f"File not found: {file_id}",
                "status": 404
            }), 404
        
        return jsonify(file_info)
        
    except Exception as e:
        logger.exception(f"Get file info error: {e}")
        return jsonify({
            "code": "internal_error",
            "message": str(e),
            "status": 500
        }), 500


@api_v1.route('/files/<file_id>/bisheng_path', methods=['GET'])
def get_file_bisheng_path(file_id: str):
    """
    获取文件的 Bisheng 路径（调试用）
    """
    try:
        bisheng_path = file_service.get_bisheng_file_path(file_id)
        if not bisheng_path:
            return jsonify({
                "code": "not_found",
                "message": f"Bisheng path not found for file: {file_id}",
                "status": 404
            }), 404
        
        return jsonify({
            "file_id": file_id,
            "bisheng_path": bisheng_path
        })
        
    except Exception as e:
        logger.exception(f"Get file info error: {e}")
        return jsonify({
            "code": "internal_error",
            "message": str(e),
            "status": 500
        }), 500
