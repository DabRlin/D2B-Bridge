# Dify to Bisheng API 中转转化服务

## 项目简介

本项目是一个 API 中转转化服务，用于将 Dify 平台的 API 请求转化为 Bisheng 平台的 API 请求，实现从 Dify 到 Bisheng 的平滑迁移。

## 背景

在从 Dify 平台迁移到 Bisheng 平台的过程中，两个平台的 API 接口调用方式不完全匹配。为了让现有基于 Dify API 的客户端无需修改即可继续工作，开发了这个中转转化服务。

## 架构

```
┌─────────────┐     Dify API      ┌──────────────────┐     Bisheng API    ┌─────────────────┐
│   客户端    │ ───────────────> │   中转转化服务    │ ─────────────────> │  Bisheng 平台   │
│  (原 Dify)  │ <─────────────── │                  │ <───────────────── │                 │
└─────────────┘     Dify API      └──────────────────┘     Bisheng API    └─────────────────┘
```

## 目录结构

```
dify_bisheng_translate/
├── API_Docs/                    # API 文档
│   ├── BISHENG API Pre.md       # Bisheng 原始文档
│   ├── BISHENG API.md           # Bisheng 整理后文档
│   ├── Dify API Pre.md          # Dify 原始文档
│   └── Dify API.md              # Dify 整理后文档
├── Platform/                    # 平台源码（参考用）
│   ├── bisheng/                 # Bisheng 平台源码
│   └── dify/                    # Dify 平台源码
├── Project_Docs/                # 项目文档
│   ├── 设计文档.md              # 总体设计
│   └── API映射表.md             # 接口映射详细说明
├── src/                         # 源代码（开发中）
├── .env.example                 # 环境变量示例
└── README.md                    # 本文件
```

## 功能特性

- [x] API 文档整理和分析
- [x] 设计文档编写
- [ ] 核心中转服务开发
- [ ] 流式响应支持
- [ ] 会话管理
- [ ] Docker 部署支持

## 快速开始

### 环境要求

- Python 3.10+
- pip 或 uv

### 安装

```bash
# 克隆项目
git clone <repository_url>
cd dify_bisheng_translate

# 安装依赖
cd src
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件，填入 Bisheng 配置
```

### 运行

```bash
cd src
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 使用

将原本发送到 Dify 的请求改为发送到本服务：

```bash
# 原 Dify 请求
curl -X POST 'http://dify-host/v1/chat-messages' ...

# 改为发送到中转服务
curl -X POST 'http://localhost:8000/v1/chat-messages' ...
```

## 文档

- [设计文档](Project_Docs/设计文档.md) - 总体架构和技术方案
- [API映射表](Project_Docs/API映射表.md) - Dify 与 Bisheng API 的详细映射关系

## 开发计划

### 第一阶段：核心功能（MVP）

- [ ] 项目初始化和基础框架
- [ ] `/chat-messages` 接口（阻塞模式）
- [ ] `/chat-messages` 接口（流式模式）
- [ ] `/chat-messages/:task_id/stop` 接口

### 第二阶段：完善功能

- [ ] 会话管理相关接口
- [ ] 消息相关接口
- [ ] 文件上传接口

### 第三阶段：生产就绪

- [ ] 完善错误处理和日志
- [ ] 编写测试用例
- [ ] Docker 化部署

## 贡献

欢迎提交 Issue 和 Pull Request。

## 许可证

Apache License 2.0
