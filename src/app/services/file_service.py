# -*- coding: utf-8 -*-
"""
文件服务
处理文件上传、存储和映射
"""
import uuid
import time
import threading
from typing import Dict, Any, Optional
from werkzeug.datastructures import FileStorage
import requests
from loguru import logger

from app.config import config
from app.utils.exceptions import BishengConnectionError, InvalidRequestError


class FileService:
    """文件服务"""
    
    def __init__(self):
        # 文件映射存储: upload_file_id -> file_info
        self._storage: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()
        
    def upload_file(self, file: FileStorage, user: str) -> Dict[str, Any]:
        """
        上传文件到 Bisheng
        
        Args:
            file: Flask 文件对象
            user: 用户标识
            
        Returns:
            Dify 格式的文件信息
        """
        # 生成唯一的 upload_file_id
        upload_file_id = uuid.uuid4().hex
        
        # 获取文件信息
        filename = file.filename
        file_content = file.read()
        file_size = len(file_content)
        file.seek(0)  # 重置文件指针
        
        # 获取文件扩展名
        extension = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
        
        # 推断 MIME 类型
        mime_type = self._get_mime_type(extension)
        
        # 上传到 Bisheng
        bisheng_file_path = self._upload_to_bisheng(file, filename)
        
        # 创建文件信息
        now = int(time.time())
        file_info = {
            "id": upload_file_id,
            "name": filename,
            "size": file_size,
            "extension": extension,
            "mime_type": mime_type,
            "created_by": user,
            "created_at": now,
            # 内部使用的 Bisheng 文件路径
            "_bisheng_file_path": bisheng_file_path
        }
        
        # 存储映射
        with self._lock:
            self._storage[upload_file_id] = file_info
            
        logger.debug(f"File stored: {upload_file_id} -> {bisheng_file_path}")
        
        # 返回时不包含内部字段
        return {k: v for k, v in file_info.items() if not k.startswith('_')}
    
    def _upload_to_bisheng(self, file: FileStorage, filename: str) -> str:
        """
        上传文件到 Bisheng
        
        使用 /api/v1/knowledge/upload 接口上传文件
        
        Returns:
            Bisheng 文件路径（MinIO URL）
        """
        # 使用 knowledge/upload 接口，这是 Bisheng 推荐的文件上传方式
        url = f"{config.BISHENG_BASE_URL}/api/v1/knowledge/upload"
        
        try:
            # 准备文件
            file_content = file.read()
            files = {
                'file': (filename, file_content, file.content_type or 'application/octet-stream')
            }
            file.seek(0)
            
            logger.info(f"Uploading file to Bisheng: {filename}, size: {len(file_content)} bytes")
            
            # 发送请求
            response = requests.post(
                url,
                files=files,
                timeout=config.REQUEST_TIMEOUT
            )
            
            logger.debug(f"Bisheng upload response: {response.status_code} - {response.text[:500]}")
            
            if response.status_code != 200:
                logger.error(f"Bisheng upload failed: {response.status_code} - {response.text}")
                raise BishengConnectionError(f"Upload failed: {response.status_code}")
            
            result = response.json()
            
            # Bisheng 返回格式: {"status_code": 200, "data": {"file_path": "..."}}
            if isinstance(result, dict):
                if 'data' in result and 'file_path' in result['data']:
                    file_path = result['data']['file_path']
                    logger.info(f"File uploaded successfully: {file_path}")
                    return file_path
                elif 'file_path' in result:
                    file_path = result['file_path']
                    logger.info(f"File uploaded successfully: {file_path}")
                    return file_path
            
            logger.error(f"Unexpected Bisheng response: {result}")
            raise BishengConnectionError("Invalid response from Bisheng")
            
        except requests.exceptions.Timeout:
            raise BishengConnectionError("Upload timeout")
        except requests.exceptions.ConnectionError as e:
            raise BishengConnectionError(f"Connection error: {e}")
    
    def get_file_info(self, upload_file_id: str) -> Optional[Dict[str, Any]]:
        """获取文件信息"""
        with self._lock:
            file_info = self._storage.get(upload_file_id)
            if file_info:
                return {k: v for k, v in file_info.items() if not k.startswith('_')}
            return None
    
    def get_bisheng_file_path(self, upload_file_id: str) -> Optional[str]:
        """获取 Bisheng 文件路径"""
        with self._lock:
            file_info = self._storage.get(upload_file_id)
            if file_info:
                return file_info.get('_bisheng_file_path')
            return None
    
    def get_bisheng_file_paths(self, upload_file_ids: list) -> list:
        """批量获取 Bisheng 文件路径"""
        paths = []
        for file_id in upload_file_ids:
            path = self.get_bisheng_file_path(file_id)
            if path:
                paths.append(path)
        return paths
    
    def _get_mime_type(self, extension: str) -> str:
        """根据扩展名获取 MIME 类型"""
        mime_types = {
            'jpg': 'image/jpeg',
            'jpeg': 'image/jpeg',
            'png': 'image/png',
            'gif': 'image/gif',
            'webp': 'image/webp',
            'pdf': 'application/pdf',
            'doc': 'application/msword',
            'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'xls': 'application/vnd.ms-excel',
            'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'ppt': 'application/vnd.ms-powerpoint',
            'pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
            'txt': 'text/plain',
            'csv': 'text/csv',
            'json': 'application/json',
            'xml': 'application/xml',
            'zip': 'application/zip',
            'mp3': 'audio/mpeg',
            'mp4': 'video/mp4',
        }
        return mime_types.get(extension, 'application/octet-stream')


# 全局文件服务实例
file_service = FileService()
