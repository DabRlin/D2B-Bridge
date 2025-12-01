# Dify 工作流编排对话型应用 API

对话应用支持会话持久化，可将之前的聊天记录作为上下文进行回答，可适用于聊天/客服 AI 等。

## 基础信息

### 基础 URL

```
http://192.168.0.241/v1
```

### 鉴权方式

Service API 使用 `API-Key` 进行鉴权。

> **安全提示**: 强烈建议开发者把 `API-Key` 放在后端存储，而非分享或者放在客户端存储，以免 `API-Key` 泄露，导致财产损失。

所有 API 请求都应在 `Authorization` HTTP Header 中包含您的 `API-Key`：

```http
Authorization: Bearer {API_KEY}
```

---

## 接口列表

### 1. 发送对话消息

- **请求方式**: `POST`
- **接口地址**: `/chat-messages`

创建会话消息。

#### Request Body

| 参数名 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `query` | string | 是 | 用户输入/提问内容 |
| `inputs` | object | 否 | 允许传入 App 定义的各变量值。包含多组键值对，每组的键对应一个特定变量，每组的值则是该变量的具体值。如果变量是文件类型，请指定一个包含 `files` 中所述键的对象。默认 `{}` |
| `response_mode` | string | 是 | 响应模式：`streaming` 流式模式（推荐），基于 SSE 实现类似打字机输出；`blocking` 阻塞模式，等待执行完毕后返回结果 |
| `user` | string | 是 | 用户标识，用于定义终端用户的身份，方便检索、统计。需保证用户标识在应用内唯一 |
| `conversation_id` | string | 否 | 会话 ID，需要基于之前的聊天记录继续对话时，必须传之前消息的 conversation_id |
| `files` | array[object] | 否 | 文件列表，适用于传入文件结合文本理解并回答问题，仅当模型支持 Vision 能力时可用 |
| `auto_generate_name` | bool | 否 | 自动生成标题，默认 `true`。若设置为 `false`，可通过调用会话重命名接口实现异步生成标题 |

**files 数组元素结构**:

| 字段名 | 类型 | 说明 |
| --- | --- | --- |
| `type` | string | 文件类型：`document`（文档）、`image`（图片）、`audio`（音频）、`video`（视频）、`custom`（其他） |
| `transfer_method` | string | 传递方式：`remote_url`（远程URL）、`local_file`（上传文件） |
| `url` | string | 文件地址（仅当 `transfer_method` 为 `remote_url` 时） |
| `upload_file_id` | string | 上传文件 ID（仅当 `transfer_method` 为 `local_file` 时） |

**支持的文件类型**:

- **document**: TXT, MD, MARKDOWN, PDF, HTML, XLSX, XLS, DOCX, CSV, EML, MSG, PPTX, PPT, XML, EPUB
- **image**: JPG, JPEG, PNG, GIF, WEBP, SVG
- **audio**: MP3, M4A, WAV, WEBM, AMR
- **video**: MP4, MOV, MPEG, MPGA
    

### Response

#### Response 格式

当 `response_mode` 为 `blocking` 时，返回 ChatCompletionResponse object。  
当 `response_mode` 为 `streaming` 时，返回 ChunkChatCompletionResponse object 流式序列。

#### ChatCompletionResponse (阻塞模式)

返回完整的 App 结果，`Content-Type` 为 `application/json`。

| 字段名 | 类型 | 说明 |
| --- | --- | --- |
| `message_id` | string | 消息唯一 ID |
| `conversation_id` | string | 会话 ID |
| `mode` | string | App 模式，固定为 `chat` |
| `answer` | string | 完整回复内容 |
| `metadata` | object | 元数据，包含 `usage`（模型用量信息）和 `retriever_resources`（引用和归属分段列表） |
| `created_at` | int | 消息创建时间戳，如：1705395332 |

#### ChunkChatCompletionResponse (流式模式)

返回 App 输出的流式块，`Content-Type` 为 `text/event-stream`。每个流式块均为 `data:` 开头，块之间以 `\n\n` 分隔。

**流式事件类型**:

| 事件类型 | 说明 |
| --- | --- |
| `message` | LLM 返回文本块事件，完整的文本以分块的方式输出 |
| `message_file` | 文件事件，表示有新文件需要展示 |
| `message_end` | 消息结束事件，收到此事件则代表流式返回结束 |
| `tts_message` | TTS 音频流事件，语音合成输出（开启自动播放才有此消息） |
| `tts_message_end` | TTS 音频流结束事件 |
| `message_replace` | 消息内容替换事件，命中审查条件时替换消息内容为预设回复 |
| `workflow_started` | workflow 开始执行 |
| `node_started` | node 开始执行 |
| `node_finished` | node 执行结束，成功失败同一事件中不同状态 |
| `workflow_finished` | workflow 执行结束，成功失败同一事件中不同状态 |
| `error` | 流式输出过程中出现的异常，收到异常事件后即结束 |
| `ping` | 每 10s 一次的 ping 事件，保持连接存活 |

**message 事件字段**:
- `task_id` (string): 任务 ID
- `message_id` (string): 消息唯一 ID
- `conversation_id` (string): 会话 ID
- `answer` (string): LLM 返回文本块内容
- `created_at` (int): 创建时间戳

**workflow_started 事件 data 字段**:
- `id` (string): workflow 执行 ID
- `workflow_id` (string): 关联 Workflow ID
- `sequence_number` (int): 自增序号，从 1 开始
- `created_at` (timestamp): 开始时间

**node_started 事件 data 字段**:
- `id` (string): workflow 执行 ID
- `node_id` (string): 节点 ID
- `node_type` (string): 节点类型
- `title` (string): 节点名称
- `index` (int): 执行序号
- `predecessor_node_id` (string): 前置节点 ID
- `inputs` (object): 节点中所有使用到的前置节点变量内容
- `created_at` (timestamp): 开始时间

**node_finished 事件 data 字段**:
- `id` (string): node 执行 ID
- `node_id` (string): 节点 ID
- `status` (string): 执行状态 `running` / `succeeded` / `failed` / `stopped`
- `outputs` (json): 输出内容
- `error` (string): 错误原因
- `elapsed_time` (float): 耗时(s)
- `execution_metadata` (json): 元数据，包含 `total_tokens`、`total_price`、`currency`

**workflow_finished 事件 data 字段**:
- `id` (string): workflow 执行 ID
- `workflow_id` (string): 关联 Workflow ID
- `status` (string): 执行状态 `running` / `succeeded` / `failed` / `stopped`
- `outputs` (json): 输出内容
- `error` (string): 错误原因
- `elapsed_time` (float): 耗时(s)
- `total_tokens` (int): 总使用 tokens
- `total_steps` (int): 总步数
- `created_at` (timestamp): 开始时间
- `finished_at` (timestamp): 结束时间

#### Errors

| HTTP 状态码 | 错误码 | 说明 |
| --- | --- | --- |
| 404 | - | 对话不存在 |
| 400 | `invalid_param` | 传入参数异常 |
| 400 | `app_unavailable` | App 配置不可用 |
| 400 | `provider_not_initialize` | 无可用模型凭据配置 |
| 400 | `provider_quota_exceeded` | 模型调用额度不足 |
| 400 | `model_currently_not_support` | 当前模型不可用 |
| 400 | `completion_request_error` | 文本生成失败 |
| 500 | - | 服务内部异常 |

#### 请求示例

```bash
curl -X POST 'http://192.168.0.241/v1/chat-messages' \
--header 'Authorization: Bearer {api_key}' \
--header 'Content-Type: application/json' \
--data-raw '{
    "inputs": {},
    "query": "What are the specs of the iPhone 13 Pro Max?",
    "response_mode": "streaming",
    "conversation_id": "",
    "user": "abc-123",
    "files": [
      {
        "type": "image",
        "transfer_method": "remote_url",
        "url": "https://cloud.dify.ai/logo/logo-site.png"
      }
    ]
}'
```

#### 响应示例

**阻塞模式响应**:

```json
{
    "event": "message",
    "message_id": "9da23599-e713-473b-982c-4328d4f5c78a",
    "conversation_id": "45701982-8118-4bc5-8e9b-64562b4555f2",
    "mode": "chat",
    "answer": "iPhone 13 Pro Max specs are listed here:...",
    "metadata": {
        "usage": {
            "prompt_tokens": 1033,
            "prompt_unit_price": "0.001",
            "prompt_price_unit": "0.001",
            "prompt_price": "0.0010330",
            "completion_tokens": 128,
            "completion_unit_price": "0.002",
            "completion_price_unit": "0.001",
            "completion_price": "0.0002560",
            "total_tokens": 1161,
            "total_price": "0.0012890",
            "currency": "USD",
            "latency": 0.7682376249867957
        },
        "retriever_resources": [
            {
                "position": 1,
                "dataset_id": "101b4c97-fc2e-463c-90b1-5261a4cdcafb",
                "dataset_name": "iPhone",
                "document_id": "8dd1ad74-0b5f-4175-b735-7d98bbbb4e00",
                "document_name": "iPhone List",
                "segment_id": "ed599c7f-2766-4294-9d1d-e5235a61270a",
                "score": 0.98457545,
                "content": "\"Model\",\"Release Date\",\"Display Size\",\"Resolution\",\"Processor\",\"RAM\",\"Storage\",\"Camera\",\"Battery\",\"Operating System\"\n\"iPhone 13 Pro Max\",\"September 24, 2021\",\"6.7 inch\",\"1284 x 2778\",\"Hexa-core (2x3.23 GHz Avalanche + 4x1.82 GHz Blizzard)\",\"6 GB\",\"128, 256, 512 GB, 1TB\",\"12 MP\",\"4352 mAh\",\"iOS 15\""
            }
        ]
    },
    "created_at": 1705407629
}
```

**流式模式响应**:

```
  data: {"event": "workflow_started", "task_id": "5ad4cb98-f0c7-4085-b384-88c403be6290", "workflow_run_id": "5ad498-f0c7-4085-b384-88cbe6290", "data": {"id": "5ad498-f0c7-4085-b384-88cbe6290", "workflow_id": "dfjasklfjdslag", "sequence_number": 1, "created_at": 1679586595}}
  data: {"event": "node_started", "task_id": "5ad4cb98-f0c7-4085-b384-88c403be6290", "workflow_run_id": "5ad498-f0c7-4085-b384-88cbe6290", "data": {"id": "5ad498-f0c7-4085-b384-88cbe6290", "node_id": "dfjasklfjdslag", "node_type": "start", "title": "Start", "index": 0, "predecessor_node_id": "fdljewklfklgejlglsd", "inputs": {}, "created_at": 1679586595}}
  data: {"event": "node_finished", "task_id": "5ad4cb98-f0c7-4085-b384-88c403be6290", "workflow_run_id": "5ad498-f0c7-4085-b384-88cbe6290", "data": {"id": "5ad498-f0c7-4085-b384-88cbe6290", "node_id": "dfjasklfjdslag", "node_type": "start", "title": "Start", "index": 0, "predecessor_node_id": "fdljewklfklgejlglsd", "inputs": {}, "outputs": {}, "status": "succeeded", "elapsed_time": 0.324, "execution_metadata": {"total_tokens": 63127864, "total_price": 2.378, "currency": "USD"},  "created_at": 1679586595}}
  data: {"event": "workflow_finished", "task_id": "5ad4cb98-f0c7-4085-b384-88c403be6290", "workflow_run_id": "5ad498-f0c7-4085-b384-88cbe6290", "data": {"id": "5ad498-f0c7-4085-b384-88cbe6290", "workflow_id": "dfjasklfjdslag", "outputs": {}, "status": "succeeded", "elapsed_time": 0.324, "total_tokens": 63127864, "total_steps": "1", "created_at": 1679586595, "finished_at": 1679976595}}
  data: {"event": "message", "message_id": "5ad4cb98-f0c7-4085-b384-88c403be6290", "conversation_id": "45701982-8118-4bc5-8e9b-64562b4555f2", "answer": " I", "created_at": 1679586595}
  data: {"event": "message", "message_id": "5ad4cb98-f0c7-4085-b384-88c403be6290", "conversation_id": "45701982-8118-4bc5-8e9b-64562b4555f2", "answer": "'m", "created_at": 1679586595}
  data: {"event": "message", "message_id": "5ad4cb98-f0c7-4085-b384-88c403be6290", "conversation_id": "45701982-8118-4bc5-8e9b-64562b4555f2", "answer": " glad", "created_at": 1679586595}
  data: {"event": "message", "message_id": "5ad4cb98-f0c7-4085-b384-88c403be6290", "conversation_id": "45701982-8118-4bc5-8e9b-64562b4555f2", "answer": " to", "created_at": 1679586595}
  data: {"event": "message", "message_id" : "5ad4cb98-f0c7-4085-b384-88c403be6290", "conversation_id": "45701982-8118-4bc5-8e9b-64562b4555f2", "answer": " meet", "created_at": 1679586595}
  data: {"event": "message", "message_id" : "5ad4cb98-f0c7-4085-b384-88c403be6290", "conversation_id": "45701982-8118-4bc5-8e9b-64562b4555f2", "answer": " you", "created_at": 1679586595}
  data: {"event": "message_end", ...}
```

---

### 2. 上传文件

- **请求方式**: `POST`
- **接口地址**: `/files/upload`

上传文件并在发送消息时使用，可实现图文多模态理解。

> **注意**: 该接口需使用 `multipart/form-data` 进行请求。

#### Request Body

| 参数名 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `file` | file | 是 | 要上传的文件 |
| `user` | string | 是 | 用户标识，必须和发送消息接口传入 user 保持一致 |

#### Response

| 字段名 | 类型 | 说明 |
| --- | --- | --- |
| `id` | uuid | 文件 ID |
| `name` | string | 文件名 |
| `size` | int | 文件大小（byte） |
| `extension` | string | 文件后缀 |
| `mime_type` | string | 文件 mime-type |
| `created_by` | uuid | 上传人 ID |
| `created_at` | timestamp | 上传时间 |

#### 请求示例

```bash
curl -X POST 'http://192.168.0.241/v1/files/upload' \
--header 'Authorization: Bearer {api_key}' \
--form 'file=@localfile;type=image/png' \
--form 'user=abc-123'
```

#### 响应示例

```json
{
  "id": "72fa9618-8f89-4a37-9b33-7e1178a24a67",
  "name": "example.png",
  "size": 1024,
  "extension": "png",
  "mime_type": "image/png",
  "created_by": 123,
  "created_at": 1577836800
}
```

---

### 3. 停止响应

- **请求方式**: `POST`
- **接口地址**: `/chat-messages/:task_id/stop`

仅支持流式模式。

#### Path 参数

| 参数名 | 类型 | 说明 |
| --- | --- | --- |
| `task_id` | string | 任务 ID，可在流式返回 Chunk 中获取 |

#### Request Body

| 参数名 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `user` | string | 是 | 用户标识 |

#### 请求示例

```bash
curl -X POST 'http://192.168.0.241/v1/chat-messages/:task_id/stop' \
-H 'Authorization: Bearer {api_key}' \
-H 'Content-Type: application/json' \
--data-raw '{ "user": "abc-123"}'
```

#### 响应示例

```json
{
  "result": "success"
}
```

---

### 4. 消息反馈（点赞）

- **请求方式**: `POST`
- **接口地址**: `/messages/:message_id/feedbacks`

消息终端用户反馈、点赞，方便应用开发者优化输出预期。

#### Path 参数

| 参数名 | 类型 | 说明 |
| --- | --- | --- |
| `message_id` | string | 消息 ID |

#### Request Body

| 参数名 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `rating` | string | 是 | 点赞 `like`，点踩 `dislike`，撤销点赞 `null` |
| `user` | string | 是 | 用户标识，需保证在应用内唯一 |
| `content` | string | 否 | 消息反馈的具体信息 |

#### 请求示例

```bash
curl -X POST 'http://192.168.0.241/v1/messages/:message_id/feedbacks' \
--header 'Authorization: Bearer {api_key}' \
--header 'Content-Type: application/json' \
--data-raw '{
    "rating": "like",
    "user": "abc-123",
    "content": "message feedback information"
}'
```

#### 响应示例

```json
{
  "result": "success"
}
```

---

### 5. 获取下一轮建议问题列表

- **请求方式**: `GET`
- **接口地址**: `/messages/{message_id}/suggested`

#### Path 参数

| 参数名 | 类型 | 说明 |
| --- | --- | --- |
| `message_id` | string | 消息 ID |

#### Query 参数

| 参数名 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `user` | string | 是 | 用户标识 |

#### 请求示例

```bash
curl -X GET 'http://192.168.0.241/v1/messages/{message_id}/suggested?user=abc-123' \
--header 'Authorization: Bearer {api_key}'
```

#### 响应示例

```json
{
  "result": "success",
  "data": ["问题1", "问题2", "问题3"]
}
```

---

### 6. 获取历史消息

- **请求方式**: `GET`
- **接口地址**: `/messages`

获取历史消息列表，滚动加载形式返回历史聊天记录，第一页返回最新 `limit` 条，倒序返回。

#### Query 参数

| 参数名 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `conversation_id` | string | 是 | 会话 ID |
| `user` | string | 是 | 用户标识 |
| `first_id` | string | 否 | 当前页第一条聊天记录的 ID，默认 null |
| `limit` | int | 否 | 返回条数，默认 20 |

#### Response

| 字段名 | 类型 | 说明 |
| --- | --- | --- |
| `data` | array[object] | 消息列表 |
| `has_more` | bool | 是否存在下一页 |
| `limit` | int | 返回条数 |

#### 请求示例

```bash
curl -X GET 'http://192.168.0.241/v1/messages?user=abc-123&conversation_id=xxx' \
--header 'Authorization: Bearer {api_key}'
```

#### 响应示例

```json
{
"limit": 20,
"has_more": false,
"data": [
    {
        "id": "a076a87f-31e5-48dc-b452-0061adbbc922",
        "conversation_id": "cd78daf6-f9e4-4463-9ff2-54257230a0ce",
        "inputs": {
            "name": "dify"
        },
        "query": "iphone 13 pro",
        "answer": "The iPhone 13 Pro, released on September 24, 2021, features a 6.1-inch display with a resolution of 1170 x 2532. It is equipped with a Hexa-core (2x3.23 GHz Avalanche + 4x1.82 GHz Blizzard) processor, 6 GB of RAM, and offers storage options of 128 GB, 256 GB, 512 GB, and 1 TB. The camera is 12 MP, the battery capacity is 3095 mAh, and it runs on iOS 15.",
        "message_files": [],
        "feedback": null,
        "retriever_resources": [
            {
                "position": 1,
                "dataset_id": "101b4c97-fc2e-463c-90b1-5261a4cdcafb",
                "dataset_name": "iPhone",
                "document_id": "8dd1ad74-0b5f-4175-b735-7d98bbbb4e00",
                "document_name": "iPhone List",
                "segment_id": "ed599c7f-2766-4294-9d1d-e5235a61270a",
                "score": 0.98457545,
                "content": "\"Model\",\"Release Date\",\"Display Size\",\"Resolution\",\"Processor\",\"RAM\",\"Storage\",\"Camera\",\"Battery\",\"Operating System\"\n\"iPhone 13 Pro Max\",\"September 24, 2021\",\"6.7 inch\",\"1284 x 2778\",\"Hexa-core (2x3.23 GHz Avalanche + 4x1.82 GHz Blizzard)\",\"6 GB\",\"128, 256, 512 GB, 1TB\",\"12 MP\",\"4352 mAh\",\"iOS 15\""
            }
        ],
        "created_at": 1705569239
    }
  ]
}
```

---

### 7. 获取会话列表

- **请求方式**: `GET`
- **接口地址**: `/conversations`

获取当前用户的会话列表，默认返回最近的 20 条。

#### Query 参数

| 参数名 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `user` | string | 是 | 用户标识 |
| `last_id` | string | 否 | 当前页最后一条记录的 ID |
| `limit` | int | 否 | 返回条数，默认 20，最大 100 |
| `sort_by` | string | 否 | 排序字段，默认 `-updated_at`。可选值：`created_at`、`-created_at`、`updated_at`、`-updated_at` |

#### Response

| 字段名 | 类型 | 说明 |
| --- | --- | --- |
| `data` | array[object] | 会话列表 |
| `has_more` | bool | 是否存在下一页 |
| `limit` | int | 返回条数 |

**data 数组元素结构**:
- `id` (string): 会话 ID
- `name` (string): 会话名称
- `inputs` (object): 用户输入参数
- `status` (string): 会话状态
- `created_at` (timestamp): 创建时间
- `updated_at` (timestamp): 更新时间

#### 请求示例

```bash
curl -X GET 'http://192.168.0.241/v1/conversations?user=abc-123&limit=20' \
--header 'Authorization: Bearer {api_key}'
```

#### 响应示例

```json
{
  "limit": 20,
  "has_more": false,
  "data": [
    {
      "id": "10799fb8-64f7-4296-bbf7-b42bfbe0ae54",
      "name": "New chat",
      "inputs": {},
      "status": "normal",
      "created_at": 1679667915,
      "updated_at": 1679667915
    }
  ]
}
```

---

### 8. 删除会话

- **请求方式**: `DELETE`
- **接口地址**: `/conversations/:conversation_id`

#### Path 参数

| 参数名 | 类型 | 说明 |
| --- | --- | --- |
| `conversation_id` | string | 会话 ID |

#### Request Body

| 参数名 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `user` | string | 是 | 用户标识 |

#### 请求示例

```bash
curl -X DELETE 'http://192.168.0.241/v1/conversations/:conversation_id' \
--header 'Authorization: Bearer {api_key}' \
--header 'Content-Type: application/json' \
--data-raw '{"user": "abc-123"}'
```

#### 响应示例

```json
{
  "result": "success"
}
```

---

### 9. 会话重命名

- **请求方式**: `POST`
- **接口地址**: `/conversations/:conversation_id/name`

对会话进行重命名，会话名称用于显示在支持多会话的客户端上。

#### Path 参数

| 参数名 | 类型 | 说明 |
| --- | --- | --- |
| `conversation_id` | string | 会话 ID |

#### Request Body

| 参数名 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `name` | string | 否 | 名称，若 `auto_generate` 为 `true` 时可不传 |
| `auto_generate` | bool | 否 | 自动生成标题，默认 `false` |
| `user` | string | 是 | 用户标识 |

#### 请求示例

```bash
curl -X POST 'http://192.168.0.241/v1/conversations/:conversation_id/name' \
--header 'Authorization: Bearer {api_key}' \
--header 'Content-Type: application/json' \
--data-raw '{"name": "", "auto_generate": true, "user": "abc-123"}'
```

#### 响应示例

```json
{
  "id": "34d511d5-56de-4f16-a997-57b379508443",
  "name": "hello",
  "inputs": {},
  "status": "normal",
  "created_at": 1732731141,
  "updated_at": 1732734510
}
```

---

### 10. 语音转文字

- **请求方式**: `POST`
- **接口地址**: `/audio-to-text`

> **注意**: 该接口需使用 `multipart/form-data` 进行请求。

#### Request Body

| 参数名 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `file` | file | 是 | 语音文件，支持格式：mp3, mp4, mpeg, mpga, m4a, wav, webm，大小限制 15MB |
| `user` | string | 是 | 用户标识 |

#### 请求示例

```bash
curl -X POST 'http://192.168.0.241/v1/audio-to-text' \
--header 'Authorization: Bearer {api_key}' \
--form 'file=@localfile;type=audio/mp3'
```

#### 响应示例

```json
{
  "text": "hello"
}
```

---

### 11. 文字转语音

- **请求方式**: `POST`
- **接口地址**: `/text-to-audio`

#### Request Body

| 参数名 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `message_id` | string | 否 | Dify 生成的消息 ID，优先使用 |
| `text` | string | 否 | 语音生成内容，当没有 message_id 时使用 |
| `user` | string | 是 | 用户标识 |

#### 请求示例

```bash
curl -o text-to-audio.mp3 -X POST 'http://192.168.0.241/v1/text-to-audio' \
--header 'Authorization: Bearer {api_key}' \
--header 'Content-Type: application/json' \
--data-raw '{"message_id": "xxx", "text": "你好Dify", "user": "abc-123"}'
```

#### 响应

返回音频文件，`Content-Type: audio/wav`

---

### 12. 获取应用基本信息

- **请求方式**: `GET`
- **接口地址**: `/info`

#### Response

| 字段名 | 类型 | 说明 |
| --- | --- | --- |
| `name` | string | 应用名称 |
| `description` | string | 应用描述 |
| `tags` | array[string] | 应用标签 |

#### 请求示例

```bash
curl -X GET 'http://192.168.0.241/v1/info' \
-H 'Authorization: Bearer {api_key}'
```

#### 响应示例

```json
{
  "name": "My App",
  "description": "This is my app.",
  "tags": ["tag1", "tag2"]
}
```

---

### 13. 获取应用参数

- **请求方式**: `GET`
- **接口地址**: `/parameters`

用于获取功能开关、输入参数名称、类型及默认值等。

#### Response

| 字段名 | 类型 | 说明 |
| --- | --- | --- |
| `opening_statement` | string | 开场白 |
| `suggested_questions` | array[string] | 开场推荐问题列表 |
| `user_input_form` | array[object] | 用户输入表单配置 |
| `file_upload` | object | 文件上传配置 |
| `system_parameters` | object | 系统参数（文件大小限制等） |

#### 请求示例

```bash
curl -X GET 'http://192.168.0.241/v1/parameters' \
--header 'Authorization: Bearer {api_key}'
```

#### 响应示例

```json
{
  "opening_statement": "nice to meet you",
  "user_input_form": [
    {
      "text-input": {
        "label": "a",
        "variable": "a",
        "required": true,
        "default": ""
      }
    }
  ],
  "file_upload": {
    "image": {
      "enabled": true,
      "number_limits": 3,
      "transfer_methods": ["remote_url", "local_file"]
    }
  },
  "system_parameters": {
    "file_size_limit": 15,
    "image_file_size_limit": 10
  }
}
```

---

### 14. 获取应用 Meta 信息

- **请求方式**: `GET`
- **接口地址**: `/meta`

用于获取工具 icon 等元信息。

#### Response

| 字段名 | 类型 | 说明 |
| --- | --- | --- |
| `tool_icons` | object | 工具图标，值可以是 URL 字符串或包含 `background` 和 `content` 的对象 |

#### 请求示例

```bash
curl -X GET 'http://192.168.0.241/v1/meta' \
-H 'Authorization: Bearer {api_key}'
```

#### 响应示例

```json
{
  "tool_icons": {
    "dalle2": "https://cloud.dify.ai/console/api/workspaces/current/tool-provider/builtin/dalle/icon",
    "api_tool": {
      "background": "#252525",
      "content": "😁"
    }
  }
}
```