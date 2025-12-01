# -*- coding: utf-8 -*-
"""
启动脚本
"""
import os
import sys

# 添加 src 目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.main import app
from app.config import config

if __name__ == '__main__':
    print(f"""
╔══════════════════════════════════════════════════════════════╗
║       Dify to Bisheng API Proxy Service                      ║
╠══════════════════════════════════════════════════════════════╣
║  Server: http://{config.SERVER_HOST}:{config.SERVER_PORT:<5}                               ║
║  Debug:  {str(config.DEBUG):<5}                                            ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    app.run(
        host=config.SERVER_HOST,
        port=config.SERVER_PORT,
        debug=config.DEBUG
    )
