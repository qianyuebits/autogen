# AutoGen Python 学习计划

这份计划只聚焦 AutoGen 的 Python 部分，学习顺序从高层 AgentChat 使用开始，再逐步深入到底层 runtime。

## 项目导览

AutoGen 是 Microsoft 维护的多智能体 AI 应用框架。这个仓库是一个 monorepo，但本学习计划只关注 Python 侧。

Python 部分位于 `python/`，它是一个 `uv` workspace，主要由几类包组成：

- `python/packages/autogen-core`：底层核心，负责事件驱动 agent、消息传递、runtime、模型接口、工具接口、memory、上下文管理等基础抽象。
- `python/packages/autogen-agentchat`：高层 AgentChat API，面向快速构建单 agent、多 agent、team、group chat、swarm 等工作流。
- `python/packages/autogen-ext`：扩展实现层，提供 OpenAI、Anthropic、Ollama、Azure 等模型客户端，以及 MCP、HTTP、GraphRAG、code execution、memory store 等集成。
- `python/packages/autogen-studio`：可视化 IDE，后端是 FastAPI，前端是 Gatsby/Tailwind，用来原型化 agent 和 workflow。
- `python/samples`：示例集合，适合用来验证 AgentChat、Core、Web UI、FastAPI、Streamlit、Chainlit 等场景。

简单理解：

- `core` 是底层协议和运行时。
- `agentchat` 是日常写 agent 应用的主入口。
- `ext` 是模型、工具、执行器、外部系统集成。
- `studio` 是可视化产品层。
- `samples` 是学习和验证用例。

## AutoGen Python 分层架构

AutoGen Python 的核心分层可以理解为：`core` 定义协议和运行时，`agentchat` 提供高层 agent/team 编排，`ext` 提供具体模型、工具、执行器和存储实现，应用和 Studio 建在这些能力之上。

```text
┌──────────────────────────────────────────────────────────────┐
│ 应用层 / 产品层                                                │
│ - 用户自己的 agent 应用                                        │
│ - python/packages/autogen-studio                              │
│ - python/samples / python/lab_*                               │
└───────────────────────────────┬──────────────────────────────┘
                                │
                                v
┌──────────────────────────────────────────────────────────────┐
│ AgentChat API：高层 agent/team 编排层                         │
│ python/packages/autogen-agentchat                             │
│                                                              │
│ - AssistantAgent / UserProxyAgent / CodeExecutorAgent         │
│ - RoundRobinGroupChat / SelectorGroupChat / Swarm             │
│ - Handoff / Termination / Stream events / UI Console          │
└───────────────────────────────┬──────────────────────────────┘
                                │ 依赖抽象
                                v
┌──────────────────────────────────────────────────────────────┐
│ Core API：底层协议、抽象和 runtime                             │
│ python/packages/autogen-core                                  │
│                                                              │
│ - AgentId / TopicId / Subscription                            │
│ - AgentRuntime / SingleThreadedAgentRuntime / RoutedAgent     │
│ - ChatCompletionClient / LLMMessage / CreateResult            │
│ - Tool / Workbench / Memory / ChatCompletionContext           │
└───────────────────────────────┬──────────────────────────────┘
                                │ 定义接口
                                v
┌──────────────────────────────────────────────────────────────┐
│ Extensions：具体实现层                                         │
│ python/packages/autogen-ext                                   │
│                                                              │
│ - OpenAI / Anthropic / Ollama / Azure 等模型客户端             │
│ - MCP / HTTP / LangChain / Semantic Kernel / GraphRAG tools   │
│ - Docker / Jupyter / local code executors                     │
│ - Redis / ChromaDB / mem0 memory                              │
└───────────────────────────────┬──────────────────────────────┘
                                │ 连接
                                v
┌──────────────────────────────────────────────────────────────┐
│ 外部系统                                                       │
│ - LLM API / MCP server / 数据库 / 文件系统 / 容器 / 浏览器等     │
└──────────────────────────────────────────────────────────────┘
```

依赖方向要记清楚：

```text
autogen-agentchat -> autogen-core
autogen-ext       -> autogen-core
autogen-studio    -> autogen-agentchat / autogen-ext
samples/lab       -> 以上各层
```

`autogen-core` 不依赖 `autogen-agentchat`。`agentchat` 是建立在 `core` 之上的高层 API；`ext` 则把 `core` 定义的抽象接到真实模型、工具、执行器和存储上。

学习顺序上，不建议一开始钻 `core runtime`。更有效的顺序是：

```text
AgentChat 用法
  -> OpenAI/Anthropic/MCP/Memory 等 Extensions
  -> Core runtime 的 AgentId / TopicId / Subscription / RoutedAgent
  -> Studio 或自己的完整应用
```

## Python Agent 组件地图

AutoGen Python 不是把 Agent 做成一个巨大的类，而是把围绕 LLM 的 agent 能力拆成一组可组合组件：

- `ChatCompletionClient`：统一不同 LLM 的调用接口，支持普通生成、流式生成、工具调用、JSON/结构化输出。
- `LLMMessage` / `CreateResult`：统一模型输入输出。`CreateResult.content` 可以是文本，也可以是 `FunctionCall` 列表。
- `ChatCompletionContext`：管理传给 LLM 的对话历史和上下文窗口。
- `Memory`：长期记忆或外部知识存储，通过 `update_context()` 注入当前模型上下文；ChromaDB 是其中一种向量存储后端实现。
- `Tool` / `Workbench`：让 LLM 能调用外部能力。`Tool` 是单个能力，`Workbench` 是一组可共享状态和生命周期的工具。
- `AssistantAgent`：最关键的组合点，把 model client、context、memory、tools、handoff、structured output、streaming 和 tool-use loop 串起来。
- `Team`：多 agent 编排层，负责 RoundRobin、Selector、Swarm、handoff 等协作模式。

一条典型运行链路是：

`用户消息 -> ChatCompletionContext -> Memory 注入 -> ChatCompletionClient -> FunctionCall -> Tool/Workbench 执行 -> 工具结果写回 Context -> 可选 LLM 反思 -> 最终消息`

学习时优先把 `AssistantAgent` 这条主线看懂，再向下拆 `models`、`tools`、`memory`、`model_context`，最后再看 `core` runtime。

## Memory 与 ChromaDB

AutoGen 使用 ChromaDB，主要是为了做向量记忆和检索增强记忆。LLM 的上下文窗口有限，不可能把所有历史、文档、用户偏好和项目知识都塞进 prompt，所以需要外部 memory store。

ChromaDB 在 AutoGen 里的角色是：

```text
autogen_core.memory.Memory
  -> autogen_ext.memory.chromadb.ChromaDBVectorMemory
  -> ChromaDB vector store
```

它不是 agent runtime，也不是 LLM，而是 `Memory` 抽象的一种具体后端。

典型流程：

```text
长期信息 / 文档片段 / 用户偏好
  -> 写入 ChromaDB
  -> 当前任务到来
  -> 用当前上下文生成查询
  -> 从 ChromaDB 语义检索相关记忆
  -> memory.update_context(model_context)
  -> 把相关记忆注入 ChatCompletionContext
  -> 调用 LLM
```

它解决的问题：

- 长期记忆：跨会话保存用户偏好、项目背景、历史结论和经验规则。
- 语义检索：不是按 key 精确查，而是按语义相似度找相关内容。
- 降低 prompt 体积：只把相关记忆注入上下文，不把所有历史都塞给模型。
- 跨会话复用：agent 重启后，记忆仍在外部存储里。
- 轻量 RAG：如果存的是文档 chunk，本质上就是知识库检索。

适合使用 ChromaDB 的场景：

- agent 需要跨会话长期记忆。
- 有一批文档或知识库要检索。
- 历史对话很多，不适合全部放进 prompt。
- 需要按语义找相关事实，而不是按固定 key 查询。
- 做研究助手、知识库问答、项目助手、客服助手。

不一定需要 ChromaDB 的场景：

- 只有短对话。
- 没有长期记忆。
- 只需要固定 system prompt。
- 数据很小，`ListMemory` 就够。
- 需要强一致结构化查询，此时 SQL 或业务数据库更合适。

## OpenAI tools 接口形态

AutoGen 当前的 OpenAI adapter 使用的是 Chat Completions API。根据 OpenAI 官方文档，Chat Completions 里的工具列表仍然通过独立的 `tools` 参数传入，而不是拼进 prompt 文本。

Chat Completions 的 function tool 结构是嵌套形式：

```python
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get current weather for a location.",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {"type": "string"},
                },
                "required": ["location"],
                "additionalProperties": False,
            },
            "strict": True,
        },
    }
]

response = client.chat.completions.create(
    model="gpt-5.5",
    messages=messages,
    tools=tools,
)
```

这和本项目 `python/packages/autogen-ext/src/autogen_ext/models/openai/_openai_client.py` 中的 `convert_tools()` 实现一致：AutoGen 先把内部 `ToolSchema` 转成 `{"type": "function", "function": {...}}`，再传给 `chat.completions.create(tools=...)`。

OpenAI 现在的新主线是 Responses API。Responses API 仍然使用独立的 `tools` 参数，但 function tool 结构更扁平：

```python
tools = [
    {
        "type": "function",
        "name": "get_weather",
        "description": "Get current weather for a location.",
        "parameters": {
            "type": "object",
            "properties": {
                "location": {"type": "string"},
            },
            "required": ["location"],
            "additionalProperties": False,
        },
        "strict": True,
    }
]

response = client.responses.create(
    model="gpt-5.5",
    input=input_items,
    tools=tools,
)
```

两者的核心差异：

- Chat Completions：`tools=[{"type": "function", "function": {...}}]`。
- Responses API：`tools=[{"type": "function", "name": ..., "parameters": ...}]`。
- Chat Completions 的工具结果通过 `{"role": "tool", "tool_call_id": ..., "content": ...}` 放回 `messages`。
- Responses API 的工具结果通过 `{"type": "function_call_output", "call_id": ..., "output": ...}` 放回下一次 `input`。

Chat Completions 的完整消息流可以简化成下面这样：

```python
# 第一次请求：给模型用户消息和工具 schema。
messages = [
    {"role": "user", "content": "北京今天多少度？"}
]

tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get current weather for a location.",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {"type": "string"},
                },
                "required": ["location"],
                "additionalProperties": False,
            },
            "strict": True,
        },
    }
]

response = client.chat.completions.create(
    model="gpt-5.5",
    messages=messages,
    tools=tools,
)
```

如果模型决定调用工具，返回的 assistant message 形态大致是：

```python
assistant_message = {
    "role": "assistant",
    "content": None,
    "tool_calls": [
        {
            "id": "call_abc123",
            "type": "function",
            "function": {
                "name": "get_weather",
                "arguments": "{\"location\":\"北京\"}",
            },
        }
    ],
}
```

应用侧解析 `tool_calls`，本地执行真正的函数：

```python
tool_result = get_weather(location="北京")
# 例如：{"temperature": "3°C", "condition": "晴"}
```

第二次请求：把上一次 assistant tool call 消息和工具结果一起放回 `messages`，让模型基于结果生成最终自然语言回答。

```python
messages.append(assistant_message)
messages.append(
    {
        "role": "tool",
        "tool_call_id": "call_abc123",
        "content": "{\"temperature\":\"3°C\",\"condition\":\"晴\"}",
    }
)

final_response = client.chat.completions.create(
    model="gpt-5.5",
    messages=messages,
    tools=tools,
)
```

这正对应 AutoGen 的内部循环：

- 模型返回 `FunctionCall`。
- AutoGen 执行 `Tool` / `Workbench`。
- 工具结果被包装成 `FunctionExecutionResultMessage`。
- 再次调用 LLM，让模型基于工具结果输出最终消息，或者继续请求更多工具调用。

Responses API 的同一流程则是 item 风格：

```python
input_items = [
    {"role": "user", "content": "北京今天多少度？"}
]

response = client.responses.create(
    model="gpt-5.5",
    input=input_items,
    tools=[
        {
            "type": "function",
            "name": "get_weather",
            "description": "Get current weather for a location.",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {"type": "string"},
                },
                "required": ["location"],
                "additionalProperties": False,
            },
            "strict": True,
        }
    ],
)

# 假设 response.output 里有一个 function_call item：
function_call = {
    "type": "function_call",
    "call_id": "call_abc123",
    "name": "get_weather",
    "arguments": "{\"location\":\"北京\"}",
}

input_items += response.output
input_items.append(
    {
        "type": "function_call_output",
        "call_id": "call_abc123",
        "output": "{\"temperature\":\"3°C\",\"condition\":\"晴\"}",
    }
)

final_response = client.responses.create(
    model="gpt-5.5",
    input=input_items,
    tools=tools,
)
```

因此，如果未来把 AutoGen 的 OpenAI adapter 从 Chat Completions 迁移到 Responses API，不能只替换 endpoint；还需要调整工具 schema 转换、工具调用结果回填格式，以及模型响应中 function call 的解析逻辑。

## OpenAI 与 Anthropic Skills 对比

OpenAI 和 Anthropic 都有 API 原生的 Skill 机制。它们的共同点是：Skill 是平台级资源，不是普通 function calling。通常需要先把本地 skill 包上传/创建到平台，平台返回 `skill_id`，后续模型请求再通过这个 ID 挂载 skill。

一个典型 skill 包通常长这样：

```text
my_skill/
  SKILL.md
  scripts/
  assets/
```

其中 `SKILL.md` 是入口说明文件，描述 skill 的用途、触发条件、工作流和可用脚本。模型不是收到一个 `skill_call` 后让应用执行，而是在执行环境中看到 skill metadata，需要时读取 `SKILL.md`，再按说明调用 shell/code execution 能力。

### OpenAI Skills

OpenAI Skills 的典型流程：

```text
本地 skill 包
  -> 上传到 OpenAI Skills
  -> 得到 skill_id
  -> Responses API 请求中启用 shell tool
  -> 在 tools[].environment.skills 里用 skill_reference 引用 skill_id
  -> 模型看到 skill 的 name / description / path
  -> 模型需要时读取 SKILL.md 并通过 shell 执行流程
```

请求形态：

```python
response = client.responses.create(
    model="gpt-5.5",
    tools=[
        {
            "type": "shell",
            "environment": {
                "type": "container_auto",
                "skills": [
                    {
                        "type": "skill_reference",
                        "skill_id": "<skill_id>",
                        "version": "latest",
                    }
                ],
            },
        }
    ],
    input="Use the skill to analyze the uploaded CSV.",
)
```

关键点：

- OpenAI Skill 挂在 Responses API 的 shell tool environment 里。
- 引用对象叫 `skill_reference`。
- `skill_id` 来自上传 skill 后平台返回的资源 ID。
- `version` 可以指定具体版本，也可以使用 `"latest"`。
- Skill 的触发权在模型；显式提示使用某个 skill 可以让行为更确定。

### Anthropic Claude Skills

Anthropic Claude 的 Agent Skills 也是先注册再引用，但 API 形态不同。它走 Messages API，并依赖 code execution container。

自定义 skill 的请求形态：

```python
response = client.beta.messages.create(
    model="claude-opus-4-8",
    max_tokens=4096,
    betas=[
        "code-execution-2025-08-25",
        "skills-2025-10-02",
    ],
    container={
        "skills": [
            {
                "type": "custom",
                "skill_id": "<skill_id>",
                "version": "latest",
            }
        ]
    },
    tools=[
        {
            "type": "code_execution_20250825",
            "name": "code_execution",
        }
    ],
    messages=[
        {
            "role": "user",
            "content": "Use the custom skill to analyze this report.",
        }
    ],
)
```

Anthropic 官方内置 skill 的形态类似，但 `type` 是 `"anthropic"`，`skill_id` 是官方给定 ID：

```python
container={
    "skills": [
        {
            "type": "anthropic",
            "skill_id": "pptx",
            "version": "latest",
        }
    ]
}
```

关键点：

- Anthropic Skill 挂在 `container.skills` 里。
- 自定义 skill 使用 `type: "custom"`。
- 官方内置 skill 使用 `type: "anthropic"`。
- 需要同时启用 code execution tool。
- `skill_id` 来自上传/创建 skill 后 Anthropic 返回的资源 ID，官方内置 skill 则使用官方给定 ID。

### 和普通 tool calling 的区别

普通 tool calling 是结构化函数调用：

```text
模型返回 tool/function call
  -> 应用执行函数
  -> 应用把 tool result 回填给模型
  -> 模型继续生成
```

Skill 机制是执行环境挂载：

```text
开发者上传 skill
  -> 请求中通过 skill_id 挂载 skill
  -> 模型看到 skill metadata
  -> 模型读取 SKILL.md
  -> 模型通过 shell/code execution 执行 skill 流程
```

因此，OpenAI 和 Anthropic 的 Skill 都可以记成一句话：API 原生 Skill 是平台级资源，先注册成 ID，再在请求里挂载给模型使用；它不是模型返回给应用执行的普通 function call。

## Runtime-managed Skill 与 Platform-managed Skill

Skill 可以分成两种架构模式：

```text
Runtime-managed Skill
= 由 agent runtime / 框架管理 skill

Platform-managed Skill
= 由模型平台管理 skill
```

### Runtime-managed Skill

这是更适合 AutoGen、LangGraph、自建 agent runtime 的模式。

流程是：

```text
runtime 本地维护 skills 列表
  -> 把 skill name / description 给模型
  -> 模型决定是否使用某个 skill
  -> 模型调用 load_skill(skill_name) / read_skill_file(path) 这类 tool
  -> runtime 读取 SKILL.md 或相关文件
  -> runtime 把内容回填给模型
  -> 后续脚本执行也由 runtime 的 shell/tool 执行器负责
```

一个最小的 skill router tool 可以长这样：

```python
tools = [
    {
        "type": "function",
        "name": "load_skill",
        "description": "Load the full instructions for a named skill.",
        "parameters": {
            "type": "object",
            "properties": {
                "skill_name": {"type": "string"},
            },
            "required": ["skill_name"],
            "additionalProperties": False,
        },
    }
]
```

模型可以先根据 skill metadata 选择：

```json
{
  "name": "load_skill",
  "arguments": {
    "skill_name": "csv-insights"
  }
}
```

runtime 执行这个 tool，读取本地文件：

```text
skills/csv-insights/SKILL.md
skills/csv-insights/scripts/
skills/csv-insights/assets/
```

再把 `SKILL.md` 或必要文件内容回填给模型。

优点：

- 跨模型：OpenAI、Claude、Gemini、Ollama 都可以通过同一套 runtime 使用。
- 不依赖平台 skill API。
- 本地 workspace、权限、版本、日志都由框架控制。
- 适合 AutoGen 这种多模型、多 runtime 框架。
- 可以把 skill 和已有 `Tool` / `Workbench` / shell executor 组合起来。

缺点：

- 如果直接把 `SKILL.md` 全文作为 tool result 回填，会占用模型上下文。
- 如果 skill 包含脚本、模板、资产文件，还需要额外实现 `read_skill_file`、`run_skill_script`、`list_skill_files` 等能力。
- 权限、安全、版本、审计都需要 runtime 自己处理。

### Platform-managed Skill

这是 OpenAI 和 Anthropic 原生 Skill API 的模式。

流程是：

```text
本地 skill 包
  -> 上传到模型平台
  -> 平台返回 skill_id
  -> API 请求中通过 skill_id 挂载 skill
  -> 平台把 skill 挂到 hosted shell / code execution container
  -> 模型看到 skill metadata
  -> 模型需要时读取 SKILL.md 并执行脚本
```

OpenAI 使用：

```text
Responses API
  -> shell tool
  -> environment.skills
  -> skill_reference
```

Anthropic 使用：

```text
Messages API
  -> container.skills
  -> code_execution tool
```

优点：

- 平台托管 skill 资源和版本。
- 请求里只需要引用 `skill_id`。
- hosted 模式下，脚本直接在平台容器中执行。
- 适合需要平台分发、平台版本管理、平台执行环境的场景。

缺点：

- 绑定具体模型平台，不是通用协议。
- 对跨模型框架不够自然。
- local runtime 场景下，最终脚本仍然要由本地 runtime 执行；上传主要解决注册、引用、版本和同步问题。

Platform-managed Skill 更适合这些情况：

- 使用平台托管执行环境：例如 OpenAI hosted shell container 或 Anthropic code execution container。此时 skill 上传后可以直接挂载到平台容器中，脚本也在平台容器里执行。
- Skill 包含脚本、模板、资产文件：例如 `scripts/build_deck.py`、`templates/company.pptx`、`assets/logo.png`。这类文件包很难只靠 function schema 表达。
- 需要跨请求复用同一套 skill：上传一次，后续请求只引用 `skill_id + version`，不用每次重新传 `SKILL.md`、脚本和模板。
- 需要平台级版本管理：例如固定使用 `version=1` 保证复现，或使用 `version="latest"` 跟随最新版。
- 不想自己实现 skill 分发和挂载：例如 skill registry、versioning、file sync、path management、artifact collection 等。
- 面向平台生态提供标准能力：例如同一套 skill 要被多个 API 调用、多个 workspace 或多个 hosted container 复用。

不适合优先使用 Platform-managed Skill 的情况：

- 目标是 AutoGen 这类跨模型 runtime，OpenAI 的 `skill_id` 不能被 Claude/Gemini/Ollama 直接复用，Anthropic 的 `skill_id` 也不能被其他平台直接识别。
- 主要在本地 workspace 执行，最终脚本仍由本地 runtime 跑。此时上传只解决平台登记、引用和版本同步，不替代本地权限和执行控制。
- 能力本质是稳定业务 API 或强约束输入输出，这时普通 function tool 通常更清晰。

### 选择原则

```text
稳定 API / 强约束输入输出 / 业务动作
  -> 普通 function tool

跨模型框架 / 本地 workspace / 自己控制权限和执行
  -> Runtime-managed Skill

平台 hosted shell 或 code execution / 平台版本管理 / 平台资源挂载
  -> Platform-managed Skill
```

对 AutoGen 来说，runtime-managed skill 更自然：框架可以把 skill 看成一种本地资源，通过 `Tool`、`Workbench`、`ChatCompletionContext` 和 core runtime 组合出跨模型的 Skill 使用机制。

## Core Runtime 学习地图

Core runtime 是 AutoGen 的消息总线和 agent 托管容器。它不负责 LLM 如何推理，也不负责工具本身如何执行；它负责让 agent 实例能够通过地址、topic 和订阅关系互相通信。

agent 托管容器主要解决的是：当应用里有很多 agent 时，谁来创建它们、怎么找到它们、怎么给它们发消息、怎么控制它们生命周期。

如果没有 runtime，多 agent 应用通常会退化成手动持有 Python 对象并互相调用：

```python
writer = WriterAgent(...)
reviewer = ReviewerAgent(...)
planner = PlannerAgent(...)

draft = await writer.handle(task)
review = await reviewer.handle(draft)
next_step = await planner.handle(review)
```

这种写法在少量对象时可以接受，但系统变复杂后会遇到几个问题：

- Agent 寻址：调用方不应该总是持有对象引用，而应该能用 `AgentId("writer", "default")` 这样的稳定地址找到 agent。
- 懒加载和实例管理：调用方不应该关心 agent 是否已经实例化、构造函数是什么、实例缓存在哪里。
- 消息投递：调用方只需要发消息，runtime 负责找到实例、构造 `MessageContext`、调用对应 handler、返回结果。
- 发布订阅：发布者不需要知道消费者是谁，只要发到 `TopicId`，runtime 根据 subscription 找到接收者。
- 生命周期控制：runtime 统一管理消息循环何时开始、何时停止、还有多少消息没处理。
- 上下文和取消：runtime 给 handler 注入 sender、topic、message id、cancellation token 等上下文。
- 状态和观测：runtime 统一处理 agent 状态保存/恢复、消息序列化、日志、tracing 和 intervention handler。

一句话：agent 托管容器把 agent 从普通 Python 对象调用，提升成可寻址、可投递、可订阅、可生命周期管理的运行单元。

它的核心职责可以拆成几类：

- 托管 agent 实例：`AgentId(type, key)` 是 agent 的地址，`type` 对应一个 agent factory，`key` 区分同一类型下的不同实例。
- 注册 agent factory：`runtime.register_factory(...)` 或 `MyAgent.register(...)` 把 agent 类型注册进 runtime。
- 点对点 RPC：`runtime.send_message(message, recipient=AgentId(...))` 发给指定 agent，并等待返回值。
- 发布订阅：`runtime.publish_message(message, topic_id=TopicId(...))` 发到 topic，由 subscription 决定哪些 agent 会收到。
- 消息队列与调度：`SingleThreadedAgentRuntime` 内部使用 asyncio queue，`runtime.start()` 后后台消费消息。
- handler 路由：`RoutedAgent` 通过 `@message_handler` 标记处理函数，runtime 把消息交给 agent 后，agent 根据消息类型找到对应 handler。
- 生命周期控制：`start()`、`stop()`、`stop_when_idle()`、`stop_when(...)` 控制 runtime 何时处理和停止处理消息。
- 状态和观测：runtime 支持 agent 状态保存/恢复、消息序列化、OpenTelemetry tracing、intervention handler。

最小心智模型：

```text
send_message:
调用方 -> AgentId(type/key) -> agent instance -> @message_handler -> 返回结果

publish_message:
调用方 -> TopicId(type/source) -> subscriptions -> AgentId(type/key) -> agent instance -> @message_handler
```

它和 AgentChat 的关系：

- `AssistantAgent` 是 LLM 应用层，负责 model、tool、memory、context。
- `Team` 是多 agent 编排层，负责 RoundRobin、Selector、Swarm、handoff。
- `Core runtime` 是底层消息系统，负责 agent 的注册、寻址、投递、订阅和生命周期。

学习 Core runtime 时，优先抓住两条消息路径：

- `AgentId -> send_message -> handler`
- `TopicId -> subscription -> AgentId -> handler`

等这两条路径能手画出来，再去看 group chat、reflection、sequential workflow 这类复杂编排。

## 1. AgentChat 基础

- [x] 阅读 `python/packages/autogen-agentchat/src/autogen_agentchat/agents/_assistant_agent.py`。
- [x] 阅读 `python/packages/autogen-agentchat/src/autogen_agentchat/messages.py`。
- [ ] 运行或阅读 `python/samples/agentchat_fastapi`。
- [ ] 运行或阅读 `python/samples/agentchat_streamlit`。
- [ ] 运行或阅读 `python/samples/agentchat_chainlit`。
- [x] 理解 `AssistantAgent.run()` 返回什么。
- [x] 理解 `AssistantAgent.run_stream()` 会 yield 哪些内容。
- [x] 区分 `TextMessage`、`ToolCallRequestEvent`、`ToolCallExecutionEvent` 和 `ToolCallSummaryMessage`。
- [ ] 对比 `reflect_on_tool_use=True` 和 `reflect_on_tool_use=False` 的行为差异。
- [x] 理解 `max_tool_iterations` 如何影响多步工具调用。

## 2. LLM 客户端与工具调用

- [ ] 阅读 `python/packages/autogen-core/src/autogen_core/models/_model_client.py`。
- [ ] 阅读 `python/packages/autogen-core/src/autogen_core/models/_types.py`。
- [ ] 阅读 `python/packages/autogen-core/src/autogen_core/tools/_base.py`。
- [ ] 阅读 `python/packages/autogen-core/src/autogen_core/tools/_workbench.py`。
- [x] 理解 `ChatCompletionClient.create()`。
- [x] 理解 `ChatCompletionClient.create_stream()`。
- [x] 理解为什么 `CreateResult.content` 既可以是文本，也可以是 `FunctionCall` 列表。
- [x] 写一个不带工具的最小 `AssistantAgent`。
- [x] 写一个把普通 Python 函数作为工具的 `AssistantAgent`。
- [x] 写一个启用 `reflect_on_tool_use=True` 的 `AssistantAgent`。

## 3. 上下文与记忆

- [ ] 阅读 `python/packages/autogen-core/src/autogen_core/model_context`。
- [ ] 阅读 `python/packages/autogen-core/src/autogen_core/memory/_base_memory.py`。
- [ ] 浏览 `python/packages/autogen-ext/src/autogen_ext/memory`。
- [ ] 阅读 `python/packages/autogen-ext/src/autogen_ext/memory/chromadb`，理解 ChromaDB 如何作为向量 memory 后端。
- [ ] 理解 `ChatCompletionContext` 是对话历史，不等同于长期记忆。
- [x] 理解 `Memory.update_context()` 如何把外部知识注入当前模型上下文。
- [ ] 对比 `UnboundedChatCompletionContext`、`BufferedChatCompletionContext`、`TokenLimitedChatCompletionContext` 和 `HeadAndTailChatCompletionContext`。
- [x] 做一个使用 `BufferedChatCompletionContext` 的小 demo。
- [x] 做一个使用 `ListMemory` 的小 demo。

## 4. 多 Agent 团队编排

- [x] 阅读 `python/packages/autogen-agentchat/src/autogen_agentchat/teams/_group_chat`。
- [x] 理解 `RoundRobinGroupChat`。
- [x] 理解 `SelectorGroupChat`。
- [x] 理解 `Swarm`。
- [x] 理解 `HandoffMessage`。
- [x] 做一个固定发言顺序的双 Agent team。
- [x] 做一个基于 handoff 的工作流，让一个 agent 把任务转交给另一个 agent。
- [x] 对比固定编排和动态 handoff 的差异。

## 5. Core Runtime

- [ ] 阅读 `python/packages/autogen-core/src/autogen_core/_agent_runtime.py`，理解 runtime 协议暴露哪些能力。
- [ ] 阅读 `python/packages/autogen-core/src/autogen_core/_agent_id.py`，理解 `AgentId(type, key)` 的寻址模型。
- [ ] 阅读 `python/packages/autogen-core/src/autogen_core/_topic.py`，理解 `TopicId(type, source)` 的广播范围。
- [ ] 阅读 `python/packages/autogen-core/src/autogen_core/_subscription.py`，理解 topic 如何映射到 agent。
- [ ] 阅读 `python/packages/autogen-core/src/autogen_core/_routed_agent.py`，理解 `@message_handler` 如何按消息类型路由。
- [ ] 阅读 `python/packages/autogen-core/src/autogen_core/_single_threaded_agent_runtime.py`，理解 queue、envelope、start/stop、投递循环。
- [ ] 运行或阅读 `python/lab_core/core_basic.py`，理解 `AgentId`、`RoutedAgent`、`@message_handler`、`send_message`。
- [ ] 运行或阅读 `python/lab_core/core_subscription.py`，理解 `TopicId`、`TypeSubscription`、`publish_message`。
- [ ] 运行或阅读 `python/lab_core/core_subscription_default.py`，理解默认 topic 和 `@default_subscription`。
- [ ] 运行或阅读 `python/lab_core/core_agent_chatagent.py`，理解 core agent 如何直接调用 `ChatCompletionClient`。
- [ ] 运行或阅读 `python/lab_core/core_workbench.py`，理解在 core 层手写 LLM tool loop。
- [ ] 运行或阅读 `python/lab_core/core_multi_sequential_workflow.py`，理解 topic 驱动的顺序工作流。
- [ ] 运行或阅读 `python/lab_core/core_multi_reflection.py`，理解多 agent review/reflection 流程。
- [ ] 运行或阅读 `python/lab_core/core_multi_group_chat.py`，理解 group chat 如何由 topic、manager、request-to-speak 组合出来。
- [ ] 阅读 `protos/agent_worker.proto`。
- [ ] 阅读 `protos/cloudevent.proto`。
- [x] 理解 AutoGen 如何把 agent 映射到事件驱动的 actor model。
- [ ] 能手画 `send_message` 路径：调用方 -> `AgentId` -> agent instance -> `@message_handler` -> 返回结果。
- [ ] 能手画 `publish_message` 路径：调用方 -> `TopicId` -> subscriptions -> `AgentId` -> agent instance -> `@message_handler`。
- [ ] 理解 local runtime、distributed runtime 和跨语言协议定义之间的关系。

## 建议练习项目

- [x] 做一个研究助手 agent，能够通过工具收集信息。
- [ ] 加入上下文管理，让助手能够处理更长的对话。
- [ ] 加入 memory，让助手能够记住稳定的用户或项目事实。
- [x] 增加一个 reviewer agent。
- [ ] 把研究助手和 reviewer 组合成一个 team。
- [ ] 加入 handoff，让研究助手可以把 review 工作转交给 reviewer。
- [ ] 在项目中记录每个 AutoGen 组件各自负责什么。

## 推荐学习顺序

- [ ] 先跑通官方 quickstart，确认本地环境可用。
- [x] 阅读 `AssistantAgent`，抓住主控制流。
- [x] 完成工具调用 demo。
- [x] 增加 context 和 memory demo。
- [x] 做一个双 Agent team。
- [ ] 按 `core_basic.py`、`core_subscription.py`、`core_workbench.py`、`core_multi_*` 的顺序研究 Core runtime。
