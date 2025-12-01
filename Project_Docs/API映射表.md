# Dify to Bisheng API 映射表

本文档详细记录 Dify API 与 Bisheng API 之间的映射关系，作为中转转化服务开发的参考。

---

## 1. 基础信息对比

| 对比项 | Dify | Bisheng |
| --- | --- | --- |
| 基础 URL | `http://192.168.0.241/v1` | `https://bisheng.dataelem.com/api/v2` |
| 鉴权 Header | `Authorization: Bearer {API_KEY}` | `Authorization: Bearer {token}` |
| 内容类型 | `application/json` | `application/json` |
| 流式响应 | `text/event-stream` (SSE) | `text/event-stream` (SSE) |

---

## 2. 核心接口映射

### 2.1 发送对话消息

#### Dify 接口

- **端点**: `POST /chat-messages`
- **请求体**:

| 参数 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `inputs` | object | 否 | 输入变量 |
| `query` | string | 是 | 用户问题 |
| `response_mode` | string | 是 | `blocking` 或 `streaming` |
| `conversation_id` | string | 否 | 会话 ID（首次为空） |
| `user` | string | 是 | 用户标识 |
| `files` | array | 否 | 文件列表 |

#### Bisheng 接口

- **端点**: `POST /workflow/invoke`
- **请求体**:

| 参数 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `workflow_id` | string | 是 | 工作流 ID |
| `session_id` | string | 否 | 会话 ID（首次为空） |
| `message_id` | string | 否 | 消息 ID |
| `input` | object | 是 | 输入内容 |

#### 转换逻辑

```python
def transform_chat_request(dify_req):
    return {
        "workflow_id": get_workflow_id(dify_req.api_key),
        "session_id": dify_req.conversation_id or "",
        "message_id": generate_message_id(),
        "input": {
            "input_node_id": {
                "user_input": dify_req.query
            }
        }
    }
```

---

### 2.2 停止响应

#### Dify 接口

- **端点**: `POST /chat-messages/:task_id/stop`
- **请求体**: `{ "user": "用户标识" }`

#### Bisheng 接口

- **端点**: `POST /workflow/stop`
- **请求体**:

| 参数 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `workflow_id` | string | 是 | 工作流 ID |
| `session_id` | string | 是 | 会话 ID |

#### 转换逻辑

```python
def transform_stop_request(task_id, user):
    session_info = get_session_by_task(task_id)
    return {
        "workflow_id": session_info.workflow_id,
        "session_id": session_info.session_id
    }
```

---

## 3. 响应格式映射

### 3.1 阻塞模式响应

#### Dify 响应格式

```json
{
    "event": "message",
    "message_id": "xxx",
    "conversation_id": "xxx",
    "mode": "chat",
    "answer": "回答内容",
    "metadata": {
        "usage": {...},
        "retriever_resources": [...]
    },
    "created_at": 1705407629
}
```

#### Bisheng 响应格式

需要从流式事件中聚合：
- 收集所有 `stream_msg` 事件的 `message` 字段
- 从 `close` 事件获取最终状态

#### 转换逻辑

```python
def transform_blocking_response(bisheng_events):
    answer = ""
    for event in bisheng_events:
        if event["event"] == "stream_msg":
            answer += event["output_schema"]["message"]
    
    return {
        "event": "message",
        "message_id": generate_id(),
        "conversation_id": bisheng_events[0].get("session_id"),
        "mode": "chat",
        "answer": answer,
        "metadata": {"usage": {}},
        "created_at": int(time.time())
    }
```

---

### 3.2 流式模式事件映射

#### 事件类型对照表

| Dify 事件 | Bisheng 事件 | 转换说明 |
| --- | --- | --- |
| `message` | `stream_msg` (status=stream) | 提取 `output_schema.message` |
| `message_end` | `stream_msg` (status=end) | 添加 metadata |
| `workflow_started` | 首个事件 | 生成 workflow_run_id |
| `workflow_finished` | `close` | 提取最终状态 |
| `node_started` | - | 需要模拟生成 |
| `node_finished` | - | 需要模拟生成 |
| `tts_message` | - | Bisheng 暂不支持 |
| `message_file` | - | 需确认 Bisheng 文件处理 |
| `error` | `close` (code!=200) | 转换错误信息 |
| `ping` | - | 中转服务自行生成 |

#### Bisheng 特有事件处理

| Bisheng 事件 | 处理方式 |
| --- | --- |
| `guide_word` | 可转换为首条 `message` 事件 |
| `guide_question` | 可存储，在 `message_end` 时作为 suggested_questions |
| `input_schema` | 特殊处理，可能需要暂停等待用户输入 |

---

### 3.3 流式事件转换示例

#### Bisheng 输入事件

```
data: {"event": "stream_msg", "node_id": "llm_xxx", "status": "stream", "output_schema": {"message": "你好"}}
```

#### 转换为 Dify 输出事件

```
data: {"event": "message", "task_id": "xxx", "message_id": "xxx", "conversation_id": "xxx", "answer": "你好", "created_at": 1705395332}
```

#### 转换代码

```python
async def transform_stream_event(bisheng_event, context):
    if bisheng_event["event"] == "stream_msg":
        if bisheng_event["status"] == "stream":
            return {
                "event": "message",
                "task_id": context.task_id,
                "message_id": context.message_id,
                "conversation_id": context.conversation_id,
                "answer": bisheng_event["output_schema"]["message"],
                "created_at": int(time.time())
            }
        elif bisheng_event["status"] == "end":
            return {
                "event": "message_end",
                "task_id": context.task_id,
                "message_id": context.message_id,
                "conversation_id": context.conversation_id,
                "metadata": {"usage": {}},
            }
    elif bisheng_event["event"] == "close":
        return {
            "event": "workflow_finished",
            "task_id": context.task_id,
            "workflow_run_id": context.workflow_run_id,
            "data": {
                "id": context.workflow_run_id,
                "status": "succeeded" if bisheng_event["code"] == 200 else "failed",
                "outputs": {},
                "elapsed_time": 0,
                "total_tokens": 0
            }
        }
```

---

## 4. 错误码映射

### Dify 错误码

| HTTP 状态码 | 错误码 | 说明 |
| --- | --- | --- |
| 400 | `invalid_param` | 参数异常 |
| 400 | `app_unavailable` | 应用不可用 |
| 400 | `provider_not_initialize` | 模型未配置 |
| 400 | `provider_quota_exceeded` | 额度不足 |
| 400 | `model_currently_not_support` | 模型不可用 |
| 400 | `completion_request_error` | 生成失败 |
| 404 | - | 对话不存在 |
| 500 | - | 服务内部异常 |

### Bisheng 错误码

| 错误码 | 说明 |
| --- | --- |
| 200 | 成功 |
| 102 | 会话不存在 |
| 其他 | 待补充 |

### 映射关系

```python
BISHENG_TO_DIFY_ERROR = {
    102: (404, None, "对话不存在"),
    # 待补充更多映射
}

def transform_error(bisheng_code, bisheng_message):
    if bisheng_code in BISHENG_TO_DIFY_ERROR:
        http_code, error_code, message = BISHENG_TO_DIFY_ERROR[bisheng_code]
        return http_code, error_code, message
    return 500, None, bisheng_message
```

---

## 5. 会话 ID 映射

### 问题

- Dify 使用 `conversation_id`
- Bisheng 使用 `session_id`
- 两者格式可能不同，需要维护映射关系

### 解决方案

```python
class SessionMapping:
    """
    存储结构:
    {
        "dify_conversation_id": {
            "bisheng_session_id": "xxx",
            "workflow_id": "xxx",
            "created_at": timestamp,
            "last_active": timestamp
        }
    }
    """
    
    def get_bisheng_session(self, conversation_id: str) -> Optional[str]:
        """根据 Dify conversation_id 获取 Bisheng session_id"""
        pass
    
    def create_mapping(self, conversation_id: str, session_id: str, workflow_id: str):
        """创建新的映射关系"""
        pass
    
    def update_from_response(self, conversation_id: str, bisheng_response: dict):
        """从 Bisheng 响应中更新 session_id"""
        # Bisheng 首次响应会返回新的 session_id
        pass
```

---

## 6. 待确认接口

以下 Dify 接口在 Bisheng 文档中未找到直接对应，需要进一步确认：

| Dify 接口 | 状态 | 备注 |
| --- | --- | --- |
| `POST /files/upload` | 待确认 | 文件上传 |
| `POST /messages/:id/feedbacks` | 待确认 | 消息反馈 |
| `GET /messages/:id/suggested` | 部分支持 | 可用 guide_question |
| `GET /messages` | 待确认 | 历史消息 |
| `GET /conversations` | 待确认 | 会话列表 |
| `DELETE /conversations/:id` | 待确认 | 删除会话 |
| `POST /conversations/:id/name` | 待确认 | 重命名 |
| `POST /audio-to-text` | 待确认 | 语音转文字 |
| `POST /text-to-audio` | 待确认 | 文字转语音 |
| `GET /info` | 待确认 | 应用信息 |
| `GET /parameters` | 待确认 | 应用参数 |
| `GET /meta` | 待确认 | Meta 信息 |

---

## 7. 特殊场景处理

### 7.1 Bisheng 表单输入场景

Bisheng 的 `input_schema` 事件表示需要用户输入，这在 Dify 中没有直接对应。

**处理方案**:
1. 将 `input_schema` 转换为特殊的 `message` 事件，提示用户需要输入
2. 或者直接返回错误，告知客户端该场景暂不支持

### 7.2 Bisheng 选择类型输出

Bisheng 支持让用户选择选项，Dify 没有对应功能。

**处理方案**:
1. 将选项以文本形式展示在 `answer` 中
2. 用户通过输入选项编号来选择

### 7.3 多轮对话状态管理

Bisheng 的多轮对话需要正确传递 `session_id` 和 `message_id`。

**处理方案**:
1. 首次对话：不传 `session_id`，从响应中获取
2. 后续对话：使用映射表中存储的 `session_id`
3. 每次对话生成新的 `message_id`

---

## 更新记录

| 日期 | 更新内容 |
| --- | --- |
| 2024-11-28 | 初稿，基于 API 文档分析 |
