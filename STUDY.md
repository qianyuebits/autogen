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

## 实现 Agent 的关键代码抽象

如果目标是理解“AutoGen 怎么实现一个 agent”，不要一开始从所有功能展开。可以先把源码压缩成三层：

```text
ChatAgent 接口层
  -> 规定高层 agent 对外长什么样

AssistantAgent 实现层
  -> 把 LLM、context、memory、tool、handoff、streaming 串成一个可运行 agent

RoutedAgent + Runtime 底层
  -> 把 agent 放到消息驱动 runtime 中，通过 typed message 路由和 topic/subscription 协作
```

### 1. 高层 agent 接口：ChatAgent

代码入口：

- `python/packages/autogen-agentchat/src/autogen_agentchat/base/_chat_agent.py`

关键抽象：

```python
class ChatAgent(ABC):
    @property
    def name(self) -> str: ...

    @property
    def description(self) -> str: ...

    @property
    def produced_message_types(self) -> Sequence[type[BaseChatMessage]]: ...

    async def on_messages(
        self,
        messages: Sequence[BaseChatMessage],
        cancellation_token: CancellationToken,
    ) -> Response: ...

    def on_messages_stream(
        self,
        messages: Sequence[BaseChatMessage],
        cancellation_token: CancellationToken,
    ) -> AsyncGenerator[BaseAgentEvent | BaseChatMessage | Response, None]: ...
```

这里定义的是 AgentChat 层 agent 的最小外形：

- `name`：team 内唯一标识。
- `description`：给 selector/team 判断能力用。
- `produced_message_types`：声明这个 agent 会产出哪些消息类型。
- `on_messages()`：非流式调用入口。
- `on_messages_stream()`：流式调用入口，能产出中间事件和最终 response。
- `save_state()` / `load_state()`：agent 状态保存和恢复。

可以迁移的设计点：

- agent 对外暴露的是“处理消息并返回 response”，不是直接暴露 LLM 调用细节。
- `description` 是编排层选择 agent 的重要元数据，不只是文档。
- streaming 不应该只是 token 流；也应该能流出 tool call、memory query、handoff、thought 等内部事件。

#### 1.1 AgentChat 的运行入口：run 与 run\_stream

`AssistantAgent.run()` 和 `Team.run()` 是面向应用层的便利入口，本质上会把 `task` 转换成 `BaseChatMessage`，再调用底层 `on_messages()`：

```text
task: str
  -> TextMessage(content=task, source="user")

task: BaseChatMessage
  -> 直接作为输入消息

task: Sequence[BaseChatMessage]
  -> 作为一组输入消息

on_messages(...)
  -> Response(chat_message=..., inner_messages=...)
  -> TaskResult(messages=input + inner_messages + final_message, stop_reason=...)
```

这里有一个容易忽略的状态语义：`run()` 会更新 agent 的内部状态，尤其是 `model_context` 中的消息历史。因此，同一个 agent 连续调用 `run()` 不是无状态函数调用；如果想隔离任务，要新建 agent、调用 `reset()`，或显式管理 `model_context` / `save_state()` / `load_state()`。

`run_stream()` 的流式粒度是 AgentChat 事件流，不只是模型 token 流：

```text
run_stream()
  -> yield 输入消息
  -> yield MemoryQueryEvent / ToolCallRequestEvent / ToolCallExecutionEvent / HandoffMessage / ...
  -> yield final TextMessage / StructuredMessage / ToolCallSummaryMessage
  -> yield TaskResult
```

`model_client_stream=True` 和 `run_stream()` 是两个不同层次：

```text
model_client_stream=True
  -> 模型客户端层的 token/chunk 流
  -> 产出 ModelClientStreamingChunkEvent

run_stream()
  -> agent 运行层的事件流
  -> 包含工具调用、memory、handoff、最终消息和 TaskResult
```

所以做 UI 时应该优先消费 `run_stream()`：它既能展示模型 token，也能展示 agent 内部执行过程。只打开 `model_client_stream=True`，并不等于拿到了完整 agent 执行轨迹。

这里的 `HandoffMessage` 不是普通文本回复，而是一条“控制权转移消息”。它的作用是告诉上层 team：当前 agent 不再继续处理，应该把后续对话交给 `target` 指定的另一个 agent。它还可以携带 `context`，把触发交接前的模型消息、工具调用和工具结果一起带给下游 agent，避免下游只看到一句“请你继续”却缺少必要上下文。

`CancellationToken` 是这条运行链路里的取消信号。它可以挂到异步 future 或工具调用上，让上游取消能传到模型请求、工具执行和 runtime handler。设计自定义 agent 时，`on_messages()` / `on_messages_stream()` 不应该忽略 `cancellation_token`，否则 UI 停止、超时控制和上层 workflow 取消都会变得不可靠。

### 2. LLM agent 的组合实现：AssistantAgent

代码入口：

- `python/packages/autogen-agentchat/src/autogen_agentchat/agents/_assistant_agent.py`

构造阶段的核心抽象：

```text
AssistantAgent.__init__()
  -> 保存 model_client
  -> 保存 system_message
  -> 将 callable tools 包装成 FunctionTool
  -> 将 handoff 配置包装成 handoff tools
  -> tools 或 workbench 二选一
  -> 如果没有传 model_context，默认 UnboundedChatCompletionContext
  -> 根据 output_content_type 决定是否默认 reflect_on_tool_use
  -> 保存 max_tool_iterations 等运行策略
```

源码里值得看的点：

- 普通 Python callable 会被自动包装成 `FunctionTool`。
- `tools` 和 `workbench` 互斥：简单能力用 tools，带生命周期/状态/外部连接的能力用 workbench。
- `handoff` 被实现成一种特殊 tool call。
- `model_context` 是可替换的，不是写死的历史数组。

运行阶段的核心抽象：

```text
on_messages_stream(messages)
  -> STEP 1: 把新消息写入 model_context
  -> STEP 2: memory.update_context(model_context)
  -> STEP 3: 调用 LLM，拿到 CreateResult
  -> STEP 4: 处理模型结果
       如果 content 是文本:
         -> 返回 TextMessage 或 StructuredMessage
       如果 content 是 FunctionCall 列表:
         -> 发出 ToolCallRequestEvent
         -> 并发执行 tool calls
         -> 发出 ToolCallExecutionEvent
         -> 将 FunctionExecutionResultMessage 写回 model_context
         -> 如果是 handoff，返回 HandoffMessage
         -> 如果还没到 max_tool_iterations，继续调用 LLM
         -> 否则 summarize 或 reflect_on_tool_use
```

一个最小 `AssistantAgent` 示例：

```python
import asyncio

from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.ui import Console
from autogen_core.memory import ListMemory, MemoryContent
from autogen_ext.models.openai import OpenAIChatCompletionClient


def get_current_time() -> str:
    """Get the current time."""
    return "The current time is 12:00 PM."


async def main() -> None:
    model_client = OpenAIChatCompletionClient(model="gpt-4.1-nano")

    memory = ListMemory()
    await memory.add(
        MemoryContent(
            content="User prefers short answers and likes pizza.",
            mime_type="text/plain",
        )
    )

    agent = AssistantAgent(
        name="assistant",
        model_client=model_client,
        system_message="You are a concise assistant.",
        tools=[get_current_time],
        memory=[memory],
        reflect_on_tool_use=True,
        max_tool_iterations=2,
    )

    await Console(
        agent.run_stream(
            task="What time is it, and what is a good quick dinner idea?"
        ),
        output_stats=True,
    )


if __name__ == "__main__":
    asyncio.run(main())
```

这个示例会触发几条关键链路：

- `tools=[get_current_time]`：普通 Python 函数会被包装成 `FunctionTool`，函数名、docstring 和类型签名会变成 tool schema。
- `memory=[memory]`：运行前会调用 `memory.update_context(model_context)`，把相关记忆注入当前上下文。
- `system_message=...`：每次调用模型时都会和 context messages 一起传给 model client。
- `reflect_on_tool_use=True`：工具执行后不会直接把工具结果当最终答案，而是再让模型综合一次。
- `max_tool_iterations=2`：如果模型拿到工具结果后继续请求工具，最多再允许一轮。
- `agent.run_stream(...)`：会流式产出 memory query、tool request、tool execution、model streaming chunk 和最终结果。

可以迁移的伪代码：

```python
async def run_agent(messages):
    await context.add_messages(messages)

    for memory in memories:
        await memory.update_context(context)

    result = await model_client.create(
        messages=[system_message] + await context.get_messages(),
        tools=await workbench.list_tools(),
    )

    for _ in range(max_tool_iterations):
        if isinstance(result.content, str):
            return TextMessage(content=result.content)

        tool_calls = result.content
        tool_results = await execute_tools(tool_calls)
        await context.add_message(FunctionExecutionResultMessage(tool_results))

        handoff = maybe_build_handoff(tool_calls, tool_results)
        if handoff:
            return handoff

        if should_continue_tool_loop():
            result = await model_client.create(
                messages=[system_message] + await context.get_messages(),
                tools=await workbench.list_tools(),
            )
        else:
            break

    if reflect_on_tool_use:
        return await reflect_with_llm(context)

    return summarize_tool_results(tool_results)
```

这就是 AutoGen 里 “LLM agent” 的主干。其他功能基本都是挂在这条主干上的策略点：

- 上下文策略：`ChatCompletionContext`
- 长期记忆：`Memory`
- 工具环境：`Workbench`
- 工具封装：`FunctionTool`
- 结构化输出：`StructuredMessage`
- 控制权转移：`HandoffMessage`
- 可观察性：各种 `BaseAgentEvent`
- 安全边界：`max_tool_iterations`、`CancellationToken`

### 2.1 结构化输出实现机制

AutoGen 的结构化输出不是只靠 prompt 提醒模型“请返回 JSON”。它把结构化输出拆成两层：

```text
AgentChat 层
  -> 用 output_content_type 声明最终消息的 Pydantic 类型

Model Client 层
  -> 把 Pydantic 类型传给具体模型客户端，让底层模型按 schema 生成
```

在 `AssistantAgent` 里，入口是 `output_content_type`：

```python
class AgentResponse(BaseModel):
    answer: str
    confidence: float


agent = AssistantAgent(
    name="assistant",
    model_client=model_client,
    output_content_type=AgentResponse,
)
```

构造时，`AssistantAgent` 会保存这个类型，并创建 `StructuredMessageFactory`：

```text
AssistantAgent.__init__()
  -> self._output_content_type = AgentResponse
  -> StructuredMessageFactory(input_model=AgentResponse)
  -> 如果 reflect_on_tool_use 没显式设置，默认改成 True
```

调用模型时，这个类型会继续往下传给 model client：

```python
model_client.create(
    llm_messages,
    tools=tools,
    json_output=output_content_type,
)
```

在 OpenAI adapter 里，`json_output` 有三种含义：

```text
json_output=True
  -> 普通 JSON mode，只保证输出是 JSON

json_output=False
  -> 文本模式

json_output=SomePydanticModel
  -> structured output，使用 Pydantic model 作为 response_format
```

当 `json_output` 是 Pydantic model 时，OpenAI adapter 会走 SDK 的 beta parse client：

```python
self._client.beta.chat.completions.parse(
    messages=create_params.messages,
    tools=create_params.tools,
    response_format=create_params.response_format,
    **create_params.create_args,
)
```

这里的 `response_format` 本质上来自 Pydantic model 转换出的 JSON Schema。对 OpenAI 来说，这不是普通 prompt 约束，而是 Structured Outputs：

```text
Pydantic model
  -> JSON Schema
  -> response_format / json_schema / strict=true
  -> OpenAI 服务端按 schema 约束生成
```

这里的“约束”发生在模型服务端的解码阶段。可以把它理解成 constrained decoding：

```text
模型每次生成下一个 token
  -> 服务端根据当前已经生成的 JSON 前缀和 schema 判断哪些 token 仍然合法
  -> 非法 token 被屏蔽
  -> 模型只能从仍可能组成合法 schema 的 token 中继续生成
```

举例：

```json
{
  "type": "object",
  "properties": {
    "status": { "type": "string", "enum": ["ok", "failed"] },
    "score": { "type": "number" }
  },
  "required": ["status", "score"],
  "additionalProperties": false
}
```

在这个 schema 下：

- 输出不能是 Markdown 或自然语言段落。
- `status` 不能生成 `"maybe"`，只能生成 `"ok"` 或 `"failed"`。
- 不能额外生成 `"reason"` 这类 schema 外字段。
- 必须包含 `status` 和 `score`。

这就是 Structured Outputs 和普通 JSON mode 的核心区别：

```text
JSON mode
  -> 保证是合法 JSON
  -> 不保证字段、类型、required、enum 都符合预期

Structured Outputs
  -> 保证符合给定 JSON Schema
  -> required key、enum、additionalProperties 等会被约束
```

OpenAI SDK 返回后，AutoGen 的 OpenAI client 并不会把 `message.parsed` 直接作为最终结果返回。它会先归一化成 AutoGen 自己的 `CreateResult`：

```python
CreateResult(
    finish_reason=...,
    content=choice.message.content,
    usage=usage,
    cached=False,
)
```

这里要注意：`CreateResult.content` 仍然是 `str | List[FunctionCall]`。也就是说，在 model client 层，结构化输出还是一个 JSON 字符串。

真正变成 Pydantic 对象是在 `AssistantAgent` 处理模型结果时：

```python
content = output_content_type.model_validate_json(
    current_model_result.content
)

return StructuredMessage[output_content_type](
    content=content,
    source=agent_name,
)
```

所以完整链路是：

```text
AssistantAgent(output_content_type=AgentResponse)
  -> model_client.create(json_output=AgentResponse)
  -> OpenAI adapter 使用 beta.chat.completions.parse(response_format=AgentResponse)
  -> OpenAI 服务端按 JSON Schema 约束 token 生成
  -> OpenAI 返回 schema-valid JSON 字符串
  -> AutoGen OpenAI client 包装成 CreateResult(content=str)
  -> AssistantAgent 调用 AgentResponse.model_validate_json(...)
  -> 返回 StructuredMessage[AgentResponse]
```

如果中间发生 tool call，结构化输出还会影响 tool-use 流程：

```text
模型先请求 tool call
  -> AutoGen 执行工具
  -> 工具结果写回 model_context
  -> 因为 output_content_type 存在，默认 reflect_on_tool_use=True
  -> 再调用一次 LLM，要求它按同一个 schema 输出最终答案
```

这也是为什么结构化输出和工具一起用时，示例里通常会把工具定义成 strict tool。模型工具参数和最终回答都要尽量变成可验证的 schema contract。

边界也要记住：

- 模型必须声明支持 `structured_output` / `json_output`。
- OpenAI Structured Outputs 支持的是 JSON Schema 的一个子集，不支持的 schema 在 strict 模式下会报错。
- 如果模型安全拒答，可能返回 refusal，而不是你的 schema 对象。
- 如果被 token limit、content filter 或异常中断，仍然需要处理 incomplete/length 等失败路径。
- AutoGen 仍然保留 `model_validate_json()` 作为框架层校验，不把服务端约束当成唯一防线。

可以迁移的设计点：

- 对外 API 接受业务类型，例如 Pydantic model，而不是让用户手写 JSON schema。
- 模型客户端负责把业务类型转换成 provider 能理解的 structured-output 参数。
- 运行时内部仍使用统一的 `CreateResult` 抽象，避免每个 provider 的返回类型污染上层 agent。
- agent 最后一层再做一次本地类型校验，并把结果包装成强类型消息。
- structured output 应该和 tool loop、reflection、streaming、错误处理一起设计，而不是只做一个“JSON 输出”开关。

### 2.2 自定义 BaseChatAgent 与模型客户端适配

`AssistantAgent` 适合快速搭建 LLM agent，但 AutoGen 的 AgentChat 层允许直接继承 `BaseChatAgent`。自定义 agent 的最小边界是：

```text
BaseChatAgent
  -> name / description
  -> produced_message_types
  -> on_messages(...)
  -> on_messages_stream(...)
  -> on_reset(...)
```

一个非 LLM agent 可以只在 `on_messages_stream()` 中产生中间 `TextMessage`，最后 yield 一个 `Response`。`on_messages()` 通常只是消费 `on_messages_stream()`，取最后的 `Response` 返回。这样可以保证同步入口和流式入口行为一致。

自定义 LLM agent 时，核心不是“把某个 SDK 塞进 agent”，而是把外部模型调用适配回 AutoGen 的消息边界：

```text
BaseChatMessage
  -> to_model_message()
  -> ChatCompletionContext.add_message(...)
  -> provider SDK request
  -> provider SDK response
  -> AssistantMessage 写回 context
  -> TextMessage / StructuredMessage 包装成 Response
```

如果要接入一个 AutoGen 还没有官方 client 的模型，有两种路线：

- 短期实验：直接写一个 `BaseChatAgent`，内部调用 provider SDK，并把输出包装成 `TextMessage`。
- 长期复用：实现 `ChatCompletionClient`，把 provider 的请求、流式、usage、tool call、structured output 能力归一化成 `CreateResult` / `CreateResult` stream。

判断该走哪条路线：

- 只需要一个特定 agent 行为，且不需要 Tool/Workbench/structured output 通用能力时，用自定义 `BaseChatAgent` 更快。
- 希望这个模型能被 `AssistantAgent`、Team、Tool loop、Context、Memory 复用时，应该实现 `ChatCompletionClient`。
- 自定义 agent 也要维护 `ChatCompletionContext`，否则多轮状态、重置、保存恢复和上下文裁剪都会缺失。

### 3. 底层消息驱动 agent：RoutedAgent

代码入口：

- `python/packages/autogen-core/src/autogen_core/_routed_agent.py`
- `python/packages/autogen-core/src/autogen_core/_single_threaded_agent_runtime.py`

关键抽象：

```python
class MyAgent(RoutedAgent):
    @message_handler
    async def handle_message(self, message: MyMessage, ctx: MessageContext) -> MyResponse:
        ...

    @event
    async def handle_event(self, message: MyEvent, ctx: MessageContext) -> None:
        ...

    @rpc
    async def handle_rpc(self, message: MyRequest, ctx: MessageContext) -> MyResponse:
        ...
```

`RoutedAgent` 做的事情：

```text
初始化时扫描类上的 handler
  -> 根据 type hint 记录 target message types
  -> 收到消息时按 type(message) 找 handler
  -> 再用 handler.router 做二次匹配
  -> 调用第一个匹配 handler
```

`SingleThreadedAgentRuntime` 做的事情：

```text
send_message()
  -> 创建 SendMessageEnvelope
  -> 放入 runtime queue
  -> runtime 找到 recipient agent
  -> 构造 MessageContext(is_rpc=True)
  -> 调用 agent.on_message()
  -> 将 response 写回 future

publish_message()
  -> 创建 PublishMessageEnvelope
  -> 放入 runtime queue
  -> subscription manager 找到订阅者
  -> 构造 MessageContext(is_rpc=False, topic_id=...)
  -> 并发投递给订阅 agents
```

可以迁移的设计点：

- 高层 `AssistantAgent` 适合做 LLM 应用；底层 `RoutedAgent` 适合做事件驱动、多 agent runtime。
- message handler 通过类型注解声明输入输出，减少运行时协议混乱。
- `MessageContext` 把 sender、topic、rpc/event、cancellation、message\_id 都放到统一上下文里。
- runtime envelope 是做 tracing、audit、pause/resume、分布式化的好边界。

### 4. 自己实现一个最小 Agent 时应该保留的骨架

如果从 AutoGen 抽象出一个可迁移的最小 agent 框架，骨架可以是：

```text
Agent
  - name
  - description
  - state
  - context
  - handle(messages) / handle_stream(messages)

ModelClient
  - create(messages, tools)
  - create_stream(messages, tools)

Context
  - add_message(message)
  - get_messages()
  - save_state() / load_state()

Memory
  - update_context(context)
  - query(query)
  - add(memory_content)

ToolEnvironment
  - list_tools()
  - call_tool(name, args)
  - start() / stop() / reset()

Runtime
  - send_message(message, recipient)
  - publish_message(message, topic)
  - register(agent_type, factory)
  - subscription manager
```

这套骨架的关键不是类名，而是边界：

- Agent 不直接拥有所有外部能力，只依赖 `ModelClient`、`Context`、`Memory`、`ToolEnvironment`。
- Memory 的“读入上下文”和“写入长期存储”要分开。
- Tool call 要有统一 schema、统一执行结果、统一错误表达。
- 多 agent 协作不要直接互相调用对象方法，优先通过 runtime message 或 handoff message。
- 每一轮都要能产出可观察事件，否则 debug agent 会很困难。

### 5. 一个贴近源码的最小 Agent 实现骨架

如果把 AutoGen 的 `AssistantAgent` 压缩到最小，可以得到下面这个实现形状。它不是完整代码，而是读源码时可以对照的骨架。

```python
class MinimalAgent:
    def __init__(
        self,
        name: str,
        model_client: ModelClient,
        tools: list[Tool] | None = None,
        memory: list[Memory] | None = None,
        context: ChatCompletionContext | None = None,
        system_message: str | None = None,
        max_tool_iterations: int = 1,
        reflect_on_tool_use: bool = False,
    ) -> None:
        self.name = name
        self.model_client = model_client
        self.workbench = StaticWorkbench(tools or [])
        self.memory = memory or []
        self.context = context or UnboundedChatCompletionContext()
        self.system_messages = [SystemMessage(system_message)] if system_message else []
        self.max_tool_iterations = max_tool_iterations
        self.reflect_on_tool_use = reflect_on_tool_use

    async def on_messages(self, messages: list[BaseChatMessage]) -> Response:
        events: list[BaseAgentEvent | BaseChatMessage] = []

        # 1. 新消息进入短期上下文。
        for message in messages:
            await self.context.add_message(message.to_model_message())

        # 2. Memory 只负责检索并注入当前上下文，不默认写入长期记忆。
        for memory in self.memory:
            result = await memory.update_context(self.context)
            if result.memories.results:
                events.append(MemoryQueryEvent(result.memories.results, source=self.name))

        # 3. 第一次调用 LLM。
        model_result = await self._call_llm()

        # 4. 处理文本回复或工具调用回复。
        final = await self._handle_model_result(model_result, events)
        return Response(chat_message=final, inner_messages=events)

    async def _call_llm(self) -> CreateResult:
        messages = self.system_messages + await self.context.get_messages()
        tools = await self.workbench.list_tools()
        return await self.model_client.create(messages=messages, tools=tools)

    async def _handle_model_result(
        self,
        model_result: CreateResult,
        events: list[BaseAgentEvent | BaseChatMessage],
    ) -> BaseChatMessage:
        for _ in range(self.max_tool_iterations):
            if isinstance(model_result.content, str):
                await self.context.add_message(
                    AssistantMessage(content=model_result.content, source=self.name)
                )
                return TextMessage(content=model_result.content, source=self.name)

            tool_calls = model_result.content
            events.append(ToolCallRequestEvent(content=tool_calls, source=self.name))

            tool_results = await asyncio.gather(
                *[self.workbench.call_tool(call.name, call.arguments) for call in tool_calls]
            )

            events.append(ToolCallExecutionEvent(content=tool_results, source=self.name))
            await self.context.add_message(FunctionExecutionResultMessage(content=tool_results))

            if self._has_handoff(tool_calls):
                return self._build_handoff_message(tool_calls, tool_results)

            model_result = await self._call_llm()

        if self.reflect_on_tool_use:
            reflected = await self._call_llm()
            return TextMessage(content=str(reflected.content), source=self.name)

        return ToolCallSummaryMessage(content=self._summarize(tool_results), source=self.name)
```

这段骨架对应 AutoGen 的关键源码位置：

- `__init__` 对应 `AssistantAgent.__init__()`：组装 model client、tools/workbench、memory、context、handoff、运行策略。
- `on_messages()` 对应 `AssistantAgent.on_messages_stream()` 的主流程：先写上下文，再注入 memory，再调模型，再处理结果。
- `_call_llm()` 对应 `_call_llm()`：把 system messages、context messages、tools 组装后交给 model client。
- `_handle_model_result()` 对应 `_process_model_result()`：处理文本、工具调用、工具结果、handoff、反思和摘要。

读源码时重点看这几个“状态写回点”：

- 用户输入会写入 `ChatCompletionContext`。
- memory 检索结果也会写入 `ChatCompletionContext`，通常是 `SystemMessage`。
- 模型要求调用工具时，会先把 assistant 的 tool call 写入上下文，再把工具结果写成 `FunctionExecutionResultMessage`。
- 只有显式调用 `memory.add()` 才会写入长期 memory；默认 agent loop 不会自动记忆新事实。
- 最终回复会作为 `TextMessage`、`StructuredMessage`、`ToolCallSummaryMessage` 或 `HandoffMessage` 返回给上层。

<br />

🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥&#x20;

**从实现角度看，一个 agent 最少要解决五件事：**

1. **输入怎么进上下文**：新消息不能每次传全量历史，否则状态边界会乱。
2. **上下文怎么给模型**：通过 `context.get_messages()` 做裁剪、过滤、记忆注入后的视图。
3. **模型怎么调用工具**：模型只产出 tool call，框架负责执行工具并把结果写回上下文。
4. **循环什么时候停**：文本回复、handoff、最大工具轮数、termination condition 都是停止边界。
5. **内部过程怎么观察**：memory query、tool request、tool execution、streaming chunk 都应该是事件。

🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥

## Core Runtime 消息系统设计

AutoGen Core Runtime 的消息系统可以理解为一个轻量 actor runtime：agent 不直接互相调用对象方法，而是通过 runtime 投递 typed message。runtime 负责排队、路由、订阅、上下文、响应 future、cancellation、tracing 和异常传播。

### 0. 如果自己架构 Core 这样的框架

你的理解基本对：Core 可以看成一个基于消息总线的 agent 编排系统。但如果更精确一点，它不是单纯的 message bus，而是：

```text
Actor Runtime
  + Direct RPC
  + Pub/Sub Event Bus
  + Agent Lifecycle Container
  + Message Handler Router
  + Cancellation / Trace / State Boundary
```

也就是说，message bus 只是中间层。真正的框架价值在于：它把 agent 变成可寻址、可托管、可路由、可观察、可取消、可分布式化的 actor。

如果从零架构这样一个 Core Runtime，可以按五层拆：

```mermaid
flowchart TD
    A["Application AgentChat Team"] --> B["Runtime API"]
    B --> C["Message Envelope Queue"]
    C --> D["Router and Subscription Manager"]
    D --> E["Agent Container"]
    E --> F["Agent Handler"]

    B --> B1["send_message direct RPC"]
    B --> B2["publish_message pub sub event"]
    C --> C1["SendMessageEnvelope"]
    C --> C2["PublishMessageEnvelope"]
    C --> C3["ResponseMessageEnvelope"]
    D --> D1["AgentId addressing"]
    D --> D2["TopicId subscriptions"]
    E --> E1["lazy create agent instance"]
    E --> E2["load and save state"]
    F --> F1["message handler dispatch"]
    F --> F2["MessageContext"]
```

每层解决的问题不同：

1. **Runtime API 层**：给上层暴露 `send_message()` 和 `publish_message()`，让调用方不用知道目标 agent 实例在哪里、是否已经创建、是否本地运行。
2. **Envelope Queue 层**：把一次投递包装成 envelope，统一承载 sender、recipient/topic、message_id、future、cancellation token 等运行时元数据。
3. **Router / Subscription 层**：direct message 通过 `AgentId` 找到一个目标；publish message 通过 `TopicId` 和 subscription 找到一组目标。
4. **Agent Container 层**：托管 agent 实例的创建、缓存、状态恢复、状态保存和关闭，避免业务代码直接管理对象生命周期。
5. **Handler Dispatch 层**：通过消息类型找到对应 handler，把业务消息和 `MessageContext` 交给 agent 处理。

这类框架最重要的架构边界是：业务消息不应该携带投递语义。投递语义放在 runtime envelope 里。

```text
业务消息：
  UserTask(content="...")
  ReviewRequest(doc_id="...")

投递语义：
  send to AgentId("reviewer", "default")
  publish to TopicId("review_events", "task_123")
  cancellation_token
  message_id
  response future
```

这样做的好处是，同一个业务消息既可以点对点发送，也可以广播；既可以本地投递，也可以未来跨进程、跨机器、跨语言传输。

更完整的运行路径可以这样看：

```text
send_message(message, recipient=AgentId)
  -> 构造 SendMessageEnvelope
  -> 放入 runtime queue
  -> queue processor 取出 envelope
  -> 根据 AgentId 获取或创建 agent instance
  -> 构造 MessageContext(is_rpc=True, sender=..., cancellation_token=...)
  -> agent.on_message(message, ctx)
  -> @message_handler 按消息类型分发
  -> handler 返回 response
  -> 构造 ResponseMessageEnvelope
  -> resolve 原 send_message 的 future
```

```text
publish_message(message, topic_id=TopicId)
  -> 构造 PublishMessageEnvelope
  -> 放入 runtime queue
  -> queue processor 取出 envelope
  -> subscription manager 根据 TopicId 找到 subscribed AgentId 列表
  -> 为每个 AgentId 获取或创建 agent instance
  -> 构造 MessageContext(is_rpc=False, topic_id=..., cancellation_token=...)
  -> agent.on_message(message, ctx)
  -> @message_handler 按消息类型分发
  -> 不要求返回给 publisher 的单一 response
```

所以如果问“如何架构这样一个框架”，核心设计题不是“怎么写一个队列”，而是这几个问题：

- **寻址模型**：agent 是按对象引用调用，还是按 `AgentId(type, key)` 寻址？
- **投递模型**：只支持 direct call，还是同时支持 RPC 与 pub/sub？
- **生命周期模型**：agent 是上层手动创建，还是 runtime lazy create 并托管状态？
- **路由模型**：handler 是大 if/else，还是按消息类型声明式路由？
- **上下文模型**：sender、topic、cancellation、message_id、trace 信息放在哪里？
- **停止与取消模型**：取消是业务消息的一部分，还是 runtime context 的能力？
- **分布式演进模型**：本地 runtime 的 envelope 能不能自然映射到 CloudEvents / gRPC / 跨语言协议？

AutoGen Core 的答案是：用 `AgentId` 做 actor 寻址，用 `TopicId` + subscription 做广播范围，用 envelope 统一投递语义，用 `MessageContext` 传运行时上下文，用 `RoutedAgent` 把消息类型映射到 handler。这样上层 AgentChat 的 team、Swarm、termination、handoff 都可以建立在同一个底层消息运行时上。

代码入口：

- `python/packages/autogen-core/src/autogen_core/_single_threaded_agent_runtime.py`
- `python/packages/autogen-core/src/autogen_core/_routed_agent.py`
- `python/packages/autogen-core/src/autogen_core/_message_context.py`
- `python/packages/autogen-core/src/autogen_core/_topic.py`
- `python/packages/autogen-core/src/autogen_core/_agent_id.py`

### 1. 消息系统的核心对象

Runtime 消息系统里最重要的是这几类对象：

```text
AgentId
  -> 一个 agent 实例的地址，例如 type + key

TopicId
  -> publish-subscribe 的主题地址，例如 topic type + source

Message
  -> 任意 Python typed object，通常是 dataclass / pydantic model

MessageContext
  -> handler 执行时拿到的上下文：sender、topic_id、is_rpc、cancellation_token、message_id

Envelope
  -> runtime 内部队列里的投递单元
```

其中 envelope 有三种：

```text
SendMessageEnvelope
  -> direct send / RPC
  -> 包含 recipient 和 future

PublishMessageEnvelope
  -> publish-subscribe event
  -> 包含 topic_id

ResponseMessageEnvelope
  -> direct send 的响应
  -> 用来 resolve 原来的 future
```

这个分层很关键：业务消息本身不需要知道自己怎么被投递；投递语义由 envelope 决定。

### 1.1 消息设计类图

AutoGen 里容易混淆的是两层“消息”：

- AgentChat 消息：`BaseChatMessage` / `BaseAgentEvent`，用于 agent 应用层、UI、team 编排和模型上下文转换。
- Core Runtime 消息：业务 payload 可以是任意 typed object；runtime 用 envelope、`AgentId`、`TopicId`、`MessageContext` 描述投递语义。

先看 AgentChat 层：

```mermaid
classDiagram
    class BaseMessage {
      <<abstract>>
      +to_text() str
      +dump() Mapping
      +load(data) Self
    }

    class BaseChatMessage {
      <<abstract>>
      +id: str
      +source: str
      +models_usage: RequestUsage?
      +metadata: Dict[str,str]
      +created_at: datetime
      +to_model_text() str
      +to_model_message() UserMessage
    }

    class BaseTextChatMessage {
      <<abstract>>
      +content: str
      +to_text() str
      +to_model_text() str
      +to_model_message() UserMessage
    }

    class BaseAgentEvent {
      <<abstract>>
      +id: str
      +source: str
      +models_usage: RequestUsage?
      +metadata: Dict[str,str]
      +created_at: datetime
    }

    class TextMessage
    class MultiModalMessage {
      +content: List[str|Image]
      +to_model_message() UserMessage
    }
    class StructuredMessage~T~ {
      +content: T
      +format_string: str?
      +to_model_message() UserMessage
    }
    class StopMessage
    class HandoffMessage {
      +target: str
      +context: List[LLMMessage]
    }
    class ToolCallSummaryMessage {
      +tool_calls: List[FunctionCall]
      +results: List[FunctionExecutionResult]
    }

    class ToolCallRequestEvent {
      +content: List[FunctionCall]
    }
    class ToolCallExecutionEvent {
      +content: List[FunctionExecutionResult]
    }
    class MemoryQueryEvent {
      +content: List[MemoryContent]
    }
    class ModelClientStreamingChunkEvent {
      +content: str
    }
    class UserInputRequestedEvent {
      +request_id: str
    }

    BaseMessage <|-- BaseChatMessage
    BaseMessage <|-- BaseAgentEvent
    BaseChatMessage <|-- BaseTextChatMessage
    BaseChatMessage <|-- MultiModalMessage
    BaseChatMessage <|-- StructuredMessage
    BaseTextChatMessage <|-- TextMessage
    BaseTextChatMessage <|-- StopMessage
    BaseTextChatMessage <|-- HandoffMessage
    BaseTextChatMessage <|-- ToolCallSummaryMessage
    BaseAgentEvent <|-- ToolCallRequestEvent
    BaseAgentEvent <|-- ToolCallExecutionEvent
    BaseAgentEvent <|-- MemoryQueryEvent
    BaseAgentEvent <|-- ModelClientStreamingChunkEvent
    BaseAgentEvent <|-- UserInputRequestedEvent
```

这个图里的边界是：

- `BaseChatMessage` 是对话中的消息，agent 会消费它，并可能把它转换成 `UserMessage` 送给模型。
- `BaseAgentEvent` 是可观察事件，主要给 UI、日志、stream 消费，不应该被当成下一轮 agent 对话输入。
- `HandoffMessage` 虽然继承自 `BaseTextChatMessage`，但语义上是控制权转移消息，`target` 会被 Swarm 用来选择下一位 speaker。
- `ToolCallRequestEvent` / `ToolCallExecutionEvent` 是过程事件；真正写回模型上下文的是 core model 层的 `AssistantMessage(content=FunctionCall...)` 和 `FunctionExecutionResultMessage`。

再看 Core Runtime 投递层：

```mermaid
classDiagram
    class AgentId {
      +type: str
      +key: str
      +from_str(agent_id) AgentId
    }

    class TopicId {
      +type: str
      +source: str
      +from_str(topic_id) TopicId
    }

    class MessageContext {
      +sender: AgentId?
      +topic_id: TopicId?
      +is_rpc: bool
      +cancellation_token: CancellationToken
      +message_id: str
    }

    class SendMessageEnvelope {
      +message: Any
      +sender: AgentId?
      +recipient: AgentId
      +future: Future
      +cancellation_token: CancellationToken
      +message_id: str
    }

    class PublishMessageEnvelope {
      +message: Any
      +sender: AgentId?
      +topic_id: TopicId
      +cancellation_token: CancellationToken
      +message_id: str
    }

    class ResponseMessageEnvelope {
      +message: Any
      +future: Future
      +sender: AgentId
      +recipient: AgentId?
    }

    class SubscriptionManager {
      +get_subscribed_recipients(topic_id) List~AgentId~
    }

    class RoutedAgent {
      +on_message(message, ctx)
      +on_message_impl(message, ctx)
    }

    SendMessageEnvelope --> AgentId : recipient
    SendMessageEnvelope --> AgentId : sender
    PublishMessageEnvelope --> TopicId : topic_id
    PublishMessageEnvelope --> AgentId : sender
    ResponseMessageEnvelope --> AgentId : sender
    ResponseMessageEnvelope --> AgentId : recipient
    MessageContext --> AgentId : sender
    MessageContext --> TopicId : topic_id
    SubscriptionManager --> TopicId : lookup
    SubscriptionManager --> AgentId : returns
    RoutedAgent --> MessageContext : handler ctx
```

这张图表达的不是继承，而是投递关系：

- `SendMessageEnvelope` 表示 direct/RPC：目标是一个明确的 `AgentId`，通过 `future` 把 response 还给 caller。
- `PublishMessageEnvelope` 表示 pub-sub：目标是一个 `TopicId`，runtime 通过 subscription 找到多个 `AgentId`。
- `ResponseMessageEnvelope` 是 direct send 的响应路径，负责 resolve 原来的 `future`。
- `MessageContext` 是 handler 看到的运行时上下文，它不属于业务 payload，而是告诉 handler 这条消息从哪里来、是不是 RPC、是否可取消。

### 2. 两种投递语义：send 与 publish

`send_message()` 是点对点 RPC：

```text
caller
  -> runtime.send_message(message, recipient=AgentId(...))
  -> 创建 SendMessageEnvelope
  -> 放入 runtime queue
  -> runtime 找到 recipient agent
  -> 构造 MessageContext(is_rpc=True, topic_id=None)
  -> 调用 recipient_agent.on_message(message, ctx)
  -> 将返回值包装成 ResponseMessageEnvelope
  -> resolve 原来的 future
  -> caller await 到 response
```

适合场景：

- 明确知道目标 agent。
- 需要拿到返回值。
- 请求/响应语义明确，例如 planner 请求某个 worker 执行任务。

`publish_message()` 是发布订阅事件：

```text
publisher
  -> runtime.publish_message(message, topic_id=TopicId(...))
  -> 创建 PublishMessageEnvelope
  -> 放入 runtime queue
  -> subscription manager 找到订阅该 topic 的 agents
  -> 为每个订阅者构造 MessageContext(is_rpc=False, topic_id=...)
  -> 并发调用 agent.on_message(message, ctx)
  -> 不把返回值作为调用者 response
```

适合场景：

- 不关心具体有哪些 agent 订阅。
- 不要求单一返回值。
- 事件广播、状态通知、group chat fan-out。

核心区别：

```text
send_message   = direct / one recipient / has response / is_rpc=True
publish_message = topic / many recipients / no caller response / is_rpc=False
```

### 3. Runtime queue 与处理循环

`SingleThreadedAgentRuntime` 内部维护一个 asyncio queue。名字叫 single-threaded，但不是“同步串行执行所有 handler”。它的含义更接近：只有一个 runtime queue 和一个事件循环调度入口；每个消息处理可以作为 asyncio task 并发运行。

核心流程：

```text
runtime.start()
  -> 后台循环不断 _process_next()

_process_next()
  -> 从 _message_queue 取 envelope
  -> 根据 envelope 类型分派：
       SendMessageEnvelope     -> _process_send()
       PublishMessageEnvelope  -> _process_publish()
       ResponseMessageEnvelope -> _process_response()
```

这个设计把“接收消息”和“处理消息”分开：

- `send_message()` / `publish_message()` 只负责创建 envelope 并入队。
- `_process_send()` / `_process_publish()` 才真正执行 agent handler。
- response 也通过 envelope 回到 queue，保证响应路径也可记录、追踪、审计。

### 4. Agent 内部如何按消息类型路由

Runtime 只负责把消息投递给某个 agent。到 agent 内部之后，`RoutedAgent` 再负责把 typed message 路由到具体 handler。

handler 声明方式：

```python
class MyAgent(RoutedAgent):
    @message_handler
    async def handle_message(self, message: MyMessage, ctx: MessageContext) -> MyResponse:
        ...

    @event
    async def handle_event(self, message: MyEvent, ctx: MessageContext) -> None:
        ...

    @rpc
    async def handle_rpc(self, message: MyRequest, ctx: MessageContext) -> MyResponse:
        ...
```

注册逻辑：

```text
RoutedAgent.__init__()
  -> _discover_handlers()
  -> 扫描类上带 is_message_handler 标记的方法
  -> 从 type hints 提取 message 参数类型
  -> 将 target type -> handler 存到 self._handlers
```

处理逻辑：

```text
RoutedAgent.on_message_impl(message, ctx)
  -> key_type = type(message)
  -> handlers = self._handlers[key_type]
  -> 按顺序找第一个 h.router(message, ctx) 为 True 的 handler
  -> await h(self, message, ctx)
  -> 如果没有匹配，走 on_unhandled_message()
```

`@event` 和 `@rpc` 的差异主要体现在 router：

- `@event` 只处理 `ctx.is_rpc == False` 的消息。
- `@rpc` 只处理 `ctx.is_rpc == True` 的消息。
- `@message_handler` 可以同时处理 event 和 RPC，也可以用 `match=` 做二次路由。

### 5. MessageContext 的作用

`MessageContext` 是 handler 执行时的运行时上下文，不是业务 payload。它让 handler 知道“这条消息是怎么来的”：

```text
sender
  -> 谁发来的消息，可能为空

topic_id
  -> publish 消息来自哪个 topic；direct send 时通常为空

is_rpc
  -> True 表示 direct send/RPC；False 表示 publish event

cancellation_token
  -> 上游取消信号

message_id
  -> 当前消息 ID，用于 tracing、日志、关联
```

这让同一个业务消息类型可以在不同投递语义下被不同 handler 处理，也让 handler 可以继续 `publish_message()` 或 `send_message()` 时继承 cancellation 语义。

### 6. 订阅系统如何支撑 group chat

publish 的关键是 subscription manager。它维护的是：

```text
TopicId / topic type
  -> subscribed AgentId list
```

GroupChat 这类高层编排就是建立在这个机制上：

```text
manager publish GroupChatStart 到 group topic
  -> 所有 participant 收到消息
  -> participant 处理后 publish GroupChatAgentResponse
  -> manager 订阅响应 topic，收集响应
  -> manager 选择下一位 speaker
  -> publish GroupChatRequestPublish 到 speaker topic
```

也就是说，多 agent team 并不是靠 manager 直接调用每个 agent 对象的方法，而是靠 topic 和 subscription 形成消息拓扑。

### 7. 可观察性和异常处理

Runtime 消息系统在几个阶段都会记录事件：

```text
SEND
  -> 消息创建并入队

DELIVER
  -> 消息被投递给具体 agent

RESPOND
  -> direct send 产生 response

EXCEPTION
  -> handler 抛错
```

同时，`send_message()` 的异常会写回原 future；`publish_message()` 的 handler 异常默认更偏后台事件语义，可以通过 runtime 配置决定是否在后续 stop/process 时抛出。

这给 agent runtime 一个重要能力：每条消息可以被追踪为“创建、投递、处理、响应或失败”的生命周期，而不只是散落的函数调用日志。

### 8. 这套消息系统适合迁移的设计

如果要在其他框架里复刻 AutoGen 的 runtime 消息系统，可以保留这些边界：

```text
业务消息
  -> 纯 payload，最好是 typed object

Envelope
  -> 投递语义：send / publish / response

Runtime queue
  -> 解耦调用者和执行者

MessageContext
  -> 保存 sender、topic、rpc/event、cancellation、message_id

RoutedAgent
  -> 通过消息类型和 match function 分派 handler

SubscriptionManager
  -> topic 到 agent 的动态拓扑

Tracing/Event log
  -> 记录 SEND / DELIVER / RESPOND / EXCEPTION
```

最小伪代码：

```python
async def send_message(message, recipient):
    future = loop.create_future()
    await queue.put(SendEnvelope(message, recipient, future))
    return await future


async def publish_message(message, topic):
    await queue.put(PublishEnvelope(message, topic))


async def process_next():
    envelope = await queue.get()

    if isinstance(envelope, SendEnvelope):
        agent = await get_agent(envelope.recipient)
        ctx = MessageContext(is_rpc=True, sender=envelope.sender)
        response = await agent.on_message(envelope.message, ctx)
        await queue.put(ResponseEnvelope(response, envelope.future))

    elif isinstance(envelope, PublishEnvelope):
        recipients = await subscriptions.get_recipients(envelope.topic)
        ctx = MessageContext(is_rpc=False, topic_id=envelope.topic)
        await asyncio.gather(
            *[
                get_agent(agent_id).on_message(envelope.message, ctx)
                for agent_id in recipients
            ]
        )

    elif isinstance(envelope, ResponseEnvelope):
        envelope.future.set_result(envelope.message)
```

这套设计的价值是：agent 可以像 actor 一样独立演进，协作关系由消息和订阅表达；上层 AgentChat 的 group chat、swarm、handoff 都可以建立在这个底层消息系统上。

## 可迁移设计与逐项学习清单

下面这组内容是从 AutoGen 中择取出来的重点。选择标准是：一方面有助于理解 agent 开发原理，另一方面其中的设计、实现和模式可以迁移到其他 agent 框架、orchestrator、harness 或应用工程中。

### 1. 消息驱动的 Agent Runtime

代码入口：

- `python/packages/autogen-core/src/autogen_core/_routed_agent.py`
- `python/packages/autogen-core/src/autogen_core/_single_threaded_agent_runtime.py`

核心原理：

AutoGen 底层不是把 agent 当成一个巨大的 `run()` 函数，而是把 agent 建模为一组 typed message handler。`RoutedAgent` 通过 `@message_handler`、`@event`、`@rpc` 声明自己能处理哪些消息；runtime 负责把 direct message、publish-subscribe message、response envelope 投递给对应 agent。

可以迁移的模式：

- 将 agent 设计成消息处理器集合，而不是一条硬编码调用链。
- 区分 RPC 和 event：RPC 期待响应，event 更适合广播和异步协作。
- 用 runtime envelope 承载 sender、recipient、topic、message\_id、cancellation、metadata。
- Runtime 统一负责 queue、subscription、agent instance、state、tracing，而不是让每个 agent 自己处理。

学习目标：

- 看懂 `RoutedAgent.on_message_impl()` 如何按消息类型路由。
- 看懂 `SingleThreadedAgentRuntime.send_message()` 和 `publish_message()` 的区别。
- 能解释 `AgentId`、`TopicId`、subscription 在多 agent 系统里的作用。

### 2. AssistantAgent 的执行流水线

代码入口：

- `python/packages/autogen-agentchat/src/autogen_agentchat/agents/_assistant_agent.py`

核心原理：

`AssistantAgent` 是 AutoGen AgentChat 层最重要的组合点。它把 model client、model context、memory、tools、workbench、handoff、structured output、streaming 和 tool-use loop 串成一条执行流水线。

典型链路：

```text
new messages
  -> 写入 model_context
  -> memory.update_context()
  -> 调用 model_client
  -> 如果返回 FunctionCall，则执行 tool/workbench
  -> 将 FunctionExecutionResultMessage 写回 context
  -> 检查 handoff
  -> 可选继续 tool loop
  -> 可选 reflect_on_tool_use
  -> 输出 TextMessage / StructuredMessage / HandoffMessage
```

可以迁移的模式：

- 把 agent 单轮执行拆成明确阶段，而不是把 prompt、工具、记忆、停止条件混在一个函数里。
- 将 `reflect_on_tool_use` 设计成显式策略：工具结果是直接返回，还是再交给模型综合。
- 将 `max_tool_iterations` 作为安全边界，避免工具调用无限循环。
- 将 streaming chunk、tool request、tool execution、final response 都作为可观察事件。

学习目标：

- 看懂模型返回文本时如何直接结束。
- 看懂模型返回多个 tool call 时如何并发执行。
- 看懂工具结果如何进入下一次模型上下文。
- 看懂 structured output 和 tool reflection 的关系。

### 3. Tool 与 Workbench 分层

代码入口：

- `python/packages/autogen-core/src/autogen_core/tools/_function_tool.py`
- `python/packages/autogen-core/src/autogen_core/tools/_static_workbench.py`

核心原理：

AutoGen 没有只把工具当成函数列表，而是拆成两层：

- `FunctionTool`：把 Python 函数包装成带 schema、参数校验、返回值序列化和 cancellation 支持的工具。
- `Workbench`：管理一组工具的生命周期、状态、调用入口和 streaming 能力。

可以迁移的模式：

- 单个工具只负责能力本身，工具容器负责注册、查找、状态、生命周期。
- 从函数签名和类型注解生成 tool schema，减少手写 JSON schema 的重复劳动。
- tool call 返回统一结构，包含 `is_error`，让模型或上层 orchestration 能区分成功与失败。
- 工具执行需要支持 cancellation，不要只依赖超时杀进程。

学习目标：

- 看懂 `FunctionTool` 如何从函数签名生成参数模型。
- 看懂同步函数如何在线程池里执行。
- 看懂 `StaticWorkbench.call_tool()` 如何统一错误格式。
- 理解为什么 MCP、浏览器、代码执行器这类工具更适合放进 Workbench，而不是裸函数列表。

### 4. Context 是可替换的 recall 策略

代码入口：

- `python/packages/autogen-core/src/autogen_core/model_context/_chat_completion_context.py`
- `python/packages/autogen-core/src/autogen_core/model_context/_buffered_chat_completion_context.py`
- `python/packages/autogen-core/src/autogen_core/model_context/_token_limited_chat_completion_context.py`
- `python/packages/autogen-core/src/autogen_core/model_context/_head_and_tail_chat_completion_context.py`

核心原理：

`ChatCompletionContext` 同时承担两件事：保存消息，以及在 `get_messages()` 时决定哪些消息真正送进模型。AutoGen 内置的是 recall、selection、truncation 策略，不是自动总结压缩。

在 `AssistantAgent` 中，用户输入、handoff 携带的上下文、工具执行结果、memory 注入内容都会先写入 `model_context`：

```text
on_messages_stream(messages)
  -> _add_messages_to_context(model_context, messages)
  -> memory.update_context(model_context)
  -> _call_llm(...)
```

真正调用模型前，`AssistantAgent` 才会取上下文视图：

```python
all_messages = await model_context.get_messages()
llm_messages = system_messages + all_messages
```

所以控制 context 大小的关键点不是 `add_message()`，而是 `get_messages()`：

```text
完整消息历史
  -> 保存在 ChatCompletionContext._messages
  -> get_messages() 决定本次送给模型的可见子集
```

如果不显式传 `model_context`，`AssistantAgent` 默认使用 `UnboundedChatCompletionContext`：

```text
AssistantAgent(..., model_context=None)
  -> self._model_context = UnboundedChatCompletionContext()
  -> get_messages() 返回全部消息
```

也就是说，默认情况下 AutoGen 不会自动裁剪上下文。

内置控制方式主要有三种：

```text
BufferedChatCompletionContext(buffer_size=N)
  -> 只保留最近 N 条消息
  -> 适合短任务、多轮问答、只关心最近上下文的场景

TokenLimitedChatCompletionContext(model_client, token_limit=N)
  -> 使用 model_client.count_tokens() / remaining_tokens() 估算 token
  -> 如果超限，从消息列表中间删除消息，直到满足 token 限制
  -> 适合希望按真实模型窗口控制成本和失败率的场景

HeadAndTailChatCompletionContext(head_size=N, tail_size=M)
  -> 保留开头 N 条和结尾 M 条
  -> 中间插入一条 `Skipped X messages.`
  -> 适合开头有任务设定、结尾有最新状态的长任务
```

🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥

它们都会额外处理 tool-call 边界。例如：

- 如果裁剪后第一条是 `FunctionExecutionResultMessage`，会把它移除，避免只有工具结果却没有对应工具调用。
- `HeadAndTailChatCompletionContext` 如果 head 最后一条是 function call，也会移除，避免保留了调用请求但丢掉后续结果。

这一点很重要：上下文裁剪不能只按数组切片做，否则容易破坏模型消息协议。

🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥

使用示例：

```python
from autogen_agentchat.agents import AssistantAgent
from autogen_core.model_context import BufferedChatCompletionContext


agent = AssistantAgent(
    name="assistant",
    model_client=model_client,
    model_context=BufferedChatCompletionContext(buffer_size=10),
)
```

如果要做“总结旧历史再替换上下文”，AutoGen 没有现成的通用自动压缩组件。正确扩展点是自己实现 `ChatCompletionContext`：

```python
from autogen_core.model_context import UnboundedChatCompletionContext


class SummarizingContext(UnboundedChatCompletionContext):
    async def get_messages(self):
        messages = await super().get_messages()
        # 这里可以：
        # 1. 保留最近消息
        # 2. 将旧消息摘要成一条 SystemMessage 或 UserMessage
        # 3. 过滤 thought / 大块工具输出
        # 4. 注入检索到的相关片段
        return compacted_messages
```

可以把 AutoGen 的 context 设计理解成：

```text
ChatCompletionContext 是 recall 策略对象
  -> 不是普通 list
  -> 也不是长期记忆库
  -> 它负责把 agent 当前状态转换成“本次模型调用可见的消息窗口”
```

可以迁移的模式：

- 将“完整历史存储”和“模型可见上下文视图”分离。
- 用 `get_messages()` 作为上下文裁剪、过滤、摘要、RAG 注入的扩展点。
- 对工具调用消息做边界处理，避免只保留 function result 而丢掉对应 function call。
- 对 reasoning model 可以过滤 `thought` 字段，降低后续上下文噪声。

学习目标：

- 理解 `BufferedChatCompletionContext` 为什么只保留最近 N 条。
- 理解 `TokenLimitedChatCompletionContext` 为什么从中间删除消息。
- 理解 `HeadAndTailChatCompletionContext` 为什么保留开头和结尾并插入 `Skipped N messages.`。
- 能自己实现一个压缩型或检索型 `ChatCompletionContext`。

### 5. Team 编排的核心是 select\_speaker

代码入口：

- `python/packages/autogen-agentchat/src/autogen_agentchat/teams/_group_chat/_base_group_chat_manager.py`
- `python/packages/autogen-agentchat/src/autogen_agentchat/teams/_group_chat/_round_robin_group_chat.py`
- `python/packages/autogen-agentchat/src/autogen_agentchat/teams/_group_chat/_selector_group_chat.py`
- `python/packages/autogen-agentchat/src/autogen_agentchat/teams/_group_chat/_swarm_group_chat.py`

核心原理：

GroupChat manager 负责通用流程：启动、转发消息、收集参与者响应、更新 thread、检查 termination、选择下一位 speaker。不同 team 的核心差异主要体现在 `select_speaker()`。

通用调度链路是：

```text
handle_start()
  -> 发布初始消息给所有参与者
  -> update_message_thread()
  -> _transition_to_next_speakers()
       -> select_speaker(thread)
       -> 记录 SelectSpeakerEvent
       -> 给选中的 speaker topic 发布 GroupChatRequestPublish

handle_agent_response()
  -> 收集 agent response
  -> update_message_thread(delta)
  -> 等所有 active speakers 回复完
  -> 检查 termination condition
  -> _transition_to_next_speakers()
```

`SelectorGroupChat` 的选择逻辑不是简单地“每轮问模型一下”。它有一条明确的优先级链：

```text
select_speaker(thread)
  -> 如果 selector_func 存在：
       调用 selector_func(thread)
       如果返回合法 speaker name，直接使用，跳过模型

  -> 否则如果 candidate_func 存在：
       调用 candidate_func(thread)
       得到候选 speaker 列表
       校验候选不为空且都属于 participants

  -> 否则：
       从全部 participants 构造候选
       如果 allow_repeated_speaker=False，排除 previous_speaker

  -> 如果候选只有 1 个：
       直接选择它

  -> 如果候选超过 1 个：
       调用 _select_speaker()，用模型选择
```

模型选择阶段会先构造三类信息：

```text
roles
  -> 每个 agent 的 name + description

participants
  -> 当前允许被选择的候选 agent name 列表

history
  -> selector manager 自己的 model_context.get_messages()
  -> 再格式化成 "<source>: <content>" 的 transcript
```

默认 selector prompt 大意是：

```text
You are in a role play game. The following roles are available:
{roles}.

Read the following conversation.
Then select the next role from {participants} to play.
Only return the role.

{history}
```

这里有两个设计细节：

- selector 使用自己的 `model_context`，不是直接把完整 `_message_thread` 原样塞给模型；因此也可以给 `SelectorGroupChat` 配 `BufferedChatCompletionContext` 来控制 selector 看到多少历史。
- 选择器的输出不是结构化 JSON，而是普通文本；AutoGen 再用 `_mentioned_agents()` 在文本里匹配 participant name。

模型返回后会做校验和重试：

```text
模型没有提到合法 agent name
  -> 追加反馈：No valid name was mentioned
  -> 重试

模型提到多个 agent name
  -> 追加反馈：Expected exactly one name
  -> 重试

模型选了 previous_speaker，但 allow_repeated_speaker=False
  -> 追加反馈：Repeated speaker is not allowed
  -> 重试

模型只提到一个合法 agent name
  -> 选择成功
```

重试次数由 `max_selector_attempts` 控制。超过次数后的 fallback 是：

```text
如果 previous_speaker 存在
  -> 使用 previous_speaker

否则
  -> 使用第一个 participant
```

典型策略：

- `RoundRobinGroupChat`：按顺序轮流说。
- `SelectorGroupChat`：用 selector function 或模型选择下一位。
- `Swarm`：根据 `HandoffMessage.target` 转移控制权。

#### Swarm 的流转图

Swarm 可以理解成一种“由当前 speaker 主动交棒”的 group chat。它不靠 manager 每轮用模型选择下一位，也不固定轮流；manager 只看消息线程里最近的 `HandoffMessage`。

```mermaid
sequenceDiagram
    participant User
    participant Team as Swarm.run_stream()
    participant Manager as SwarmGroupChatManager
    participant Alice as Alice Container
    participant Bob as Bob Container

    User->>Team: task="What is Bob's birthday?"
    Team->>Manager: GroupChatStart(messages=[TextMessage])
    Manager->>Manager: validate_group_state()
    Manager->>Manager: update_message_thread(start messages)
    Manager->>Manager: select_speaker(thread)
    Note over Manager: 空 thread 或无 handoff 时<br/>使用 _current_speaker<br/>初始为 participants[0]
    Manager->>Alice: GroupChatRequestPublish

    Alice->>Alice: agent.on_messages_stream(buffer)
    Alice-->>Manager: GroupChatAgentResponse(Response)
    Manager->>Manager: delta = inner_messages + chat_message
    Manager->>Manager: update_message_thread(delta)

    alt Alice 返回 TextMessage
        Manager->>Manager: 没有 HandoffMessage
        Manager->>Manager: select_speaker() 保持 Alice
        Manager->>Alice: GroupChatRequestPublish
    else Alice 返回 HandoffMessage(target="Bob")
        Manager->>Manager: select_speaker() 倒序找到最新 HandoffMessage
        Manager->>Manager: _current_speaker = "Bob"
        Manager->>Bob: GroupChatRequestPublish
    end

    Bob->>Bob: agent.on_messages_stream(buffer)
    Bob-->>Manager: GroupChatAgentResponse(Response)
    Manager->>Manager: 检查 termination / max_turns
    Manager-->>Team: 输出消息或 GroupChatTermination
```

核心状态流可以画得更紧凑：

```mermaid
flowchart TD
    A[GroupChatStart] --> B[validate_group_state]
    B --> C[把 start messages 写入 _message_thread]
    C --> D[select_speaker]

    D --> E{thread 里最近的<br/>HandoffMessage?}
    E -- 没有 --> F[使用 _current_speaker]
    E -- 有 --> G[_current_speaker = HandoffMessage.target]

    F --> H[向 speaker topic 发布<br/>GroupChatRequestPublish]
    G --> H

    H --> I[ChatAgentContainer 调用<br/>agent.on_messages_stream]
    I --> J[发布 GroupChatAgentResponse]
    J --> K[Manager 收集 delta<br/>inner_messages + chat_message]
    K --> L[追加到 _message_thread]
    L --> M{termination condition<br/>或 max_turns 命中?}
    M -- 是 --> N[GroupChatTermination]
    M -- 否 --> D
```

这套流转里有几个关键点：

- 初始 speaker 是 `participants[0]`。如果一开始没有 handoff，Swarm 会继续让当前 speaker 发言。
- `HandoffMessage.target` 必须是合法 participant name；`validate_group_state()` 会检查启动消息或历史线程里的 handoff target。
- participant 并不是直接被 manager 调 Python 方法；manager 发布 `GroupChatRequestPublish` 到该 participant 的 topic，`ChatAgentContainer` 再调用真实 agent。
- agent 的返回会被包装成 `GroupChatAgentResponse` 回到 manager；manager 把 `inner_messages + chat_message` 作为 delta 追加到 `_message_thread`。
- Swarm 的选择逻辑只看最新 handoff。没有 handoff 就不换人，有 handoff 就确定换到 `target`。
- 如果配了 `HandoffTermination(target="user")`，handoff 到 user 可以作为 human-in-the-loop 的暂停点；用户后续可以用新的 `HandoffMessage(source="user", target="Alice", ...)` 恢复流程。

可以迁移的模式：

- 多 agent 编排的关键不是 agent 列表，而是控制权如何转移。
- 将 speaker selection 独立成策略，比把 workflow 写死在 loop 里更可扩展。
- 支持 selector function 优先、模型 selector 兜底，是很实用的工程模式。
- selector 需要 validation 和 retry，不能盲信模型输出的名字。
- candidate function 是一个很好的工程扩展点：先用确定性逻辑缩小候选，再交给模型做语义选择。
- selector 自己也应该有 context 策略，否则长对话下 speaker selection 也会遇到上下文膨胀。

学习目标：

- 看懂 `BaseGroupChatManager.handle_start()` 和 `handle_agent_response()`。
- 看懂 `_apply_termination_condition()` 和 `_transition_to_next_speakers()`。
- 比较 RoundRobin、Selector、Swarm 三种 speaker selection 的差异。
- 看懂 `SelectorGroupChatManager.select_speaker()` 的 selector\_func、candidate\_func、model selector 三段优先级。
- 看懂 `_mentioned_agents()` 为什么要做名字匹配、校验和 retry。
- 能设计一个自己的 `select_speaker()` 策略。

### 6. TerminationCondition 是可组合状态机

代码入口：

- `python/packages/autogen-agentchat/src/autogen_agentchat/base/_termination.py`
- `python/packages/autogen-agentchat/src/autogen_agentchat/conditions/_terminations.py`

核心原理：

AutoGen 把停止条件设计成 stateful callable。每次收到增量消息后，termination condition 判断是否返回 `StopMessage`。停止条件可以通过 `&` 和 `|` 组合。

`TerminationCondition.__call__()` 的输入不是完整历史，而是本次新增的 delta messages：

```text
handle_start(GroupChatStart)
  -> update_message_thread(start messages)
  -> termination_condition(start messages)

handle_agent_response(GroupChatAgentResponse)
  -> delta = response.inner_messages + response.chat_message
  -> update_message_thread(delta)
  -> termination_condition(delta)
```

所以 termination condition 如果需要跨轮累计，就必须自己保存状态：

- `MaxMessageTermination` 内部维护 `_message_count`。
- `TokenUsageTermination` 内部累计 prompt / completion / total tokens。
- `TextMentionTermination` 命中后设置 `_terminated=True`。
- `AndTerminationCondition` 会保存已经命中的 stop messages，等所有子条件都命中后再停。

触发后的执行路径是：

```mermaid
flowchart TD
    A[Manager 收到 delta] --> B[termination_condition(delta)]
    B --> C{返回 StopMessage?}
    C -- 否 --> D[继续 _transition_to_next_speakers]
    C -- 是 --> E[reset termination condition]
    E --> F[_current_turn = 0]
    F --> G[_signal_termination(stop_message)]
    G --> H[发布 GroupChatTermination 到 output topic]
    H --> I[写入 output_message_queue]
    I --> J[本次 team.run_stream 结束]
```

也就是说，termination 一旦命中，就不会再走下一轮：

```text
_transition_to_next_speakers()
  -> select_speaker()
  -> GroupChatRequestPublish
```

输出层面，`run_stream()` 会收到 `GroupChatTermination`，其中包含 termination condition 返回的 `StopMessage`。

示意：

```python
termination = MaxMessageTermination(10) | TextMentionTermination("TERMINATE")
```

常见例子：

```python
from autogen_agentchat.conditions import (
    ExternalTermination,
    FunctionCallTermination,
    HandoffTermination,
    MaxMessageTermination,
    TextMentionTermination,
    TimeoutTermination,
    TokenUsageTermination,
)

# 1. 最多 10 条 chat message。默认不统计 ToolCallRequestEvent 这类 agent event。
termination = MaxMessageTermination(10)

# 2. 任意消息文本里出现 TERMINATE 就停。
termination = TextMentionTermination("TERMINATE")

# 3. Swarm handoff 到 user 时停，常用于 human-in-the-loop 暂停点。
termination = HandoffTermination(target="user")

# 4. token budget 达到上限时停。
termination = TokenUsageTermination(max_total_token=8000)

# 5. 某个工具被执行后停，例如把 submit_final_answer 当成完成出口。
termination = FunctionCallTermination("submit_final_answer")

# 6. 外部按钮或超时停。
external = ExternalTermination()
termination = external | TimeoutTermination(60)
external.set()

# 7. 组合：最多 10 条，或模型说 TERMINATE。
termination = MaxMessageTermination(10) | TextMentionTermination("TERMINATE")
```

`max_turns` 要单独记：它不是 `TerminationCondition` 子类，而是 `BaseGroupChatManager` 里的另一道硬限制。每次 agent/team response 后，manager 可以递增 `_current_turn`；如果 `_current_turn >= max_turns`，manager 也会构造 `StopMessage` 并发出 `GroupChatTermination`。

可以迁移的模式：

- 停止逻辑不要散落在 while loop 的多个 `if` 中。
- 将最大轮数、文本命中、token budget、handoff、人类介入等停止条件统一成对象。
- 停止条件应当可 reset，因为 team 或 agent 可能被复用。
- AND/OR 组合能让应用层表达复杂控制条件，而不改 runtime。
- termination condition 检查 delta，长期计数或预算必须放在 condition 自己的内部状态里。
- 命中 termination 后要走统一终止事件，而不是让各个 agent 自己决定是否停止整个 team。

学习目标：

- 看懂 `TerminationCondition.__call__()` 的输入为什么是 delta messages。
- 看懂 `AndTerminationCondition` 和 `OrTerminationCondition` 如何组合 StopMessage。
- 看懂 `MaxMessageTermination`、`TextMentionTermination`、`FunctionalTermination` 的实现。

### 7. Handoff 要结构化建模

代码入口：

- `python/packages/autogen-agentchat/src/autogen_agentchat/base/_handoff.py`
- `python/packages/autogen-agentchat/src/autogen_agentchat/messages.py`
- `python/packages/autogen-agentchat/src/autogen_agentchat/agents/_assistant_agent.py`
- `python/packages/autogen-agentchat/src/autogen_agentchat/teams/_group_chat/_swarm_group_chat.py`

核心原理：

AutoGen 将 agent 间交接建模为 `HandoffMessage`，而不是只靠自然语言说“请某某继续”。AssistantAgent 检测到 handoff tool call 后，会生成带 target 和 context 的 handoff message；Swarm 再依据这个 target 选择下一位 speaker。

可以把它理解成多 agent 系统里的“下一棒交接单”：

```text
当前 agent
  -> 模型决定调用 handoff tool，例如 transfer_to_reviewer()
  -> AssistantAgent 执行这个特殊 tool
  -> 生成 HandoffMessage(source=current, target="reviewer", content=..., context=...)
  -> 当前 agent 本轮结束，不再继续普通 tool reflection
  -> Swarm 读取最近的 HandoffMessage.target
  -> 下一轮让 reviewer 发言
```

`HandoffMessage` 解决的是控制权归属问题，不是内容生成问题。普通 `TextMessage` 只能表达“我建议 reviewer 看一下”；`HandoffMessage` 则能让 team manager 确定地改变下一位 speaker。

它的关键字段是：

- `source`：谁发起交接。
- `target`：交给谁，必须是 team 里合法的 participant name。
- `content`：交接说明，通常来自 handoff tool 的返回消息。
- `context`：传给目标 agent 的模型上下文，通常包含触发 handoff 的 tool call 和 tool result。

为什么要带 `context`：handoff 经常发生在工具调用之后，比如 planner 查完资料后转给 reviewer。如果只转一段自然语言，reviewer 可能不知道前面调用了什么工具、拿到了什么结果。`context` 把这些 LLMMessage 一起传过去，让目标 agent 能接着原来的推理现场工作。

和 `SelectorGroupChat` 的区别：

```text
SelectorGroupChat
  -> manager 根据规则或模型选择下一位 speaker
  -> 控制权主要在 manager

Swarm + HandoffMessage
  -> 当前 speaker 主动声明 target
  -> 控制权由 agent 通过结构化消息转移
```

可以迁移的模式：

- handoff 是控制权转移，应该是结构化消息。
- handoff 至少需要 `source`、`target`、`content`、`context`。
- 交接时要携带必要工具调用和工具结果，避免下游 agent 重新推断上下文。
- 人机协作也可以用同一套 handoff：target 可以是 human/user/reviewer/executor。

学习目标：

- 看懂 AssistantAgent 如何把 handoff tool call 转成 `HandoffMessage`。
- 看懂 Swarm 如何从最新 handoff message 选择当前 speaker。
- 理解为什么多个 handoff 同时出现时只执行第一个，并且建议关闭 parallel tool calls。

### 8. Component 配置系统

代码入口：

- `python/packages/autogen-core/src/autogen_core/_component_config.py`

核心原理：

AutoGen 用 `ComponentModel(provider, component_type, version, config)` 描述可加载组件。许多模型客户端、工具、workbench、termination、context 都支持 `dump_component()` 和 `load_component()`。

可以迁移的模式：

- 将运行对象和声明式配置分离。
- provider 字符串负责定位实现类，Pydantic config 负责参数校验。
- 给组件加 `component_type` 和 `component_version`，为后续迁移和兼容留空间。
- 注意安全边界：像 `FunctionTool` 从 config 恢复时会执行代码，只能加载可信来源。

学习目标：

- 看懂 `dump_component()` 如何生成 provider/config。
- 看懂 `load_component()` 如何 import provider 并校验 schema。
- 理解哪些组件适合配置化，哪些不适合从不可信配置中恢复。

### 建议学习顺序

如果后面逐项学习，建议按下面顺序推进：

1. `AssistantAgent`：先理解单 agent 的完整执行管线。
2. `ChatCompletionContext`：理解上下文不是历史数组，而是 recall 策略。
3. `Tool` / `Workbench`：理解工具能力和工具环境的分层。
4. `TerminationCondition`：理解 agent loop 如何安全停止。
5. `BaseGroupChatManager` / `select_speaker`：理解多 agent 编排的控制权转移。
6. `HandoffMessage` / `Swarm`：理解结构化交接。
7. `RoutedAgent` / `SingleThreadedAgentRuntime`：理解更底层的事件驱动 runtime。
8. `ComponentModel`：理解工程化复用、配置化和可迁移加载。

一句话总结：AutoGen 最值得迁移的不是某个具体 API，而是这些边界划分：`Agent logic / runtime delivery / context view / tool environment / team policy / termination state / handoff message / component config`。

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

### ChromaDB memory 一开始用什么检索

默认实现里，ChromaDB memory 不是先靠另一套 memory 去找 memory，而是直接用当前模型上下文里的最后一条消息做语义查询。

代码入口：

- `python/packages/autogen-ext/src/autogen_ext/memory/chromadb/_chromadb.py`
- `ChromaDBVectorMemory.update_context()`

默认链路：

```text
model_context.get_messages()
  -> 取最后一条消息 messages[-1]
  -> 如果 content 是字符串，就作为 query_text
  -> self.query(query_text)
  -> ChromaDB 将 query_text 向量化
  -> 在 collection 中做 similarity search
  -> 返回 top-k memory
  -> 拼成 SystemMessage 注入 model_context
```

所以第一次或每一次检索的触发信号，本质上都是“当前用户输入 / 当前任务上下文”。如果 memory store 里还没有内容，检索结果就是空；memory 需要先通过 `memory.add(MemoryContent(...))` 写入。

这里要区分三件事：

- `Memory` 抽象只规定 `update_context()` 和 `query()`，具体怎么构造 query 由实现决定。
- `ChromaDBVectorMemory` 默认只用最后一条上下文消息做 query。
- ChromaDB 负责向量相似度检索，embedding function 可以是默认 Sentence Transformer、OpenAI embedding 或自定义 embedding。

这个默认策略很朴素，适合“当前问题和记忆内容语义上直接相关”的场景。如果当前消息很短、指代很多，或需要结合多轮上下文，应该重写 `update_context()`，例如：

- 用最近 N 条消息拼成 query。
- 让 LLM 先根据当前上下文生成检索 query。
- 同时做关键词过滤和向量检索。
- 按 metadata 先过滤项目、用户、时间范围，再做语义检索。
- 对检索结果做 rerank，再注入 context。

### memory 什么时候被写入

AutoGen 里要区分两种“更新”：

- `memory.update_context(model_context)`：读取 memory，检索相关内容，并注入当前模型上下文。
- `memory.add(MemoryContent(...))`：写入长期 memory store，例如写入 ChromaDB collection。

`AssistantAgent` 默认运行链路只会自动调用 `update_context()`，不会在每轮对话结束后自动调用 `add()`。也就是说，默认的 ChromaDB memory 更像“检索增强上下文”，不是“自动学习系统”。

默认读链路：

```text
新消息进入 AssistantAgent
  -> 写入 ChatCompletionContext
  -> 调用 memory.update_context(model_context)
  -> ChromaDB 检索相关记忆
  -> 把检索结果注入当前 context
  -> 调用 LLM
```

默认写链路：

```text
无自动写入
```

如果希望 agent 自动沉淀长期记忆，需要应用层或自定义组件显式调用：

```text
对话产生新信息
  -> 判断是否值得保存
  -> 抽取为 MemoryContent
  -> await memory.add(...)
```

这个设计比较保守：框架提供 memory 的存储、检索和上下文注入接口，但默认不替应用决定“什么值得记住”。自动写入通常需要额外策略，例如：

- 对用户偏好、项目事实、长期约束做显式抽取。
- 只在任务结束或用户确认后写入。
- 给 memory 加 metadata，例如来源、时间、项目、可信度、过期策略。
- 对候选记忆做去重、更新或覆盖，而不是无脑 append。
- 将“写入 memory”做成 tool、hook、middleware 或自定义 `Memory` 实现。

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

### 1. AgentChat 基础

- [x] 阅读 `python/packages/autogen-agentchat/src/autogen_agentchat/agents/_assistant_agent.py`。
- [x] 阅读 `python/packages/autogen-agentchat/src/autogen_agentchat/messages.py`。
- [ ] 运行或阅读 `python/samples/agentchat_fastapi`。
- [ ] 运行或阅读 `python/samples/agentchat_streamlit`。
- [ ] 运行或阅读 `python/samples/agentchat_chainlit`。
- [x] 理解 `AssistantAgent.run()` 返回什么。
- [x] 理解 `AssistantAgent.run_stream()` 会 yield 哪些内容。
- [x] 理解 `run()` 会更新 agent 内部状态，不是无状态函数调用。
- [x] 区分 `run_stream()` 的 agent 事件流和 `model_client_stream=True` 的模型 token 流。
- [x] 区分 `TextMessage`、`ToolCallRequestEvent`、`ToolCallExecutionEvent` 和 `ToolCallSummaryMessage`。
- [x] 对比 `reflect_on_tool_use=True` 和 `reflect_on_tool_use=False` 的行为差异。
- [x] 理解 `max_tool_iterations` 如何影响多步工具调用。
- [ ] 做一个开启 `model_client_stream=True` 的 demo，观察 `ModelClientStreamingChunkEvent`。

### 2. LLM 客户端与工具调用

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
- [ ] 阅读 `python/packages/autogen-agentchat/src/autogen_agentchat/agents/_base_chat_agent.py` 或对应 `BaseChatAgent` 实现。
- [ ] 写一个继承 `BaseChatAgent` 的非 LLM 自定义 agent。
- [ ] 写一个直接适配第三方 SDK 的自定义 LLM agent。
- [x] 对比“自定义 `BaseChatAgent`”和“实现 `ChatCompletionClient`”两条接入新模型的路线。

### 3. 上下文与记忆

- [ ] 阅读 `python/packages/autogen-core/src/autogen_core/model_context`。
- [ ] 阅读 `python/packages/autogen-core/src/autogen_core/memory/_base_memory.py`。
- [ ] 浏览 `python/packages/autogen-ext/src/autogen_ext/memory`。
- [ ] 阅读 `python/packages/autogen-ext/src/autogen_ext/memory/chromadb`，理解 ChromaDB 如何作为向量 memory 后端。
- [x] 理解 `ChatCompletionContext` 是对话历史，不等同于长期记忆。
- [x] 理解 `Memory.update_context()` 如何把外部知识注入当前模型上下文。
- [x] 对比 `UnboundedChatCompletionContext`、`BufferedChatCompletionContext`、`TokenLimitedChatCompletionContext` 和 `HeadAndTailChatCompletionContext`。
- [x] 做一个使用 `BufferedChatCompletionContext` 的小 demo。
- [x] 做一个使用 `ListMemory` 的小 demo。

### 4. 多 Agent 团队编排

- [x] 阅读 `python/packages/autogen-agentchat/src/autogen_agentchat/teams/_group_chat`。
- [x] 理解 `RoundRobinGroupChat`。
- [x] 理解 `SelectorGroupChat`。
- [x] 理解 `Swarm`。
- [x] 理解 `HandoffMessage`。
- [x] 做一个固定发言顺序的双 Agent team。
- [x] 做一个基于 handoff 的工作流，让一个 agent 把任务转交给另一个 agent。
- [x] 对比固定编排和动态 handoff 的差异。

### 5. Core Runtime

- [ ] 阅读 `python/packages/autogen-core/src/autogen_core/_agent_runtime.py`，理解 runtime 协议暴露哪些能力。
- [ ] 阅读 `python/packages/autogen-core/src/autogen_core/_agent_id.py`，理解 `AgentId(type, key)` 的寻址模型。
- [ ] 阅读 `python/packages/autogen-core/src/autogen_core/_topic.py`，理解 `TopicId(type, source)` 的广播范围。
- [ ] 阅读 `python/packages/autogen-core/src/autogen_core/_subscription.py`，理解 topic 如何映射到 agent。
- [ ] 阅读 `python/packages/autogen-core/src/autogen_core/_routed_agent.py`，理解 `@message_handler` 如何按消息类型路由。
- [ ] 阅读 `python/packages/autogen-core/src/autogen_core/_single_threaded_agent_runtime.py`，理解 queue、envelope、start/stop、投递循环。
- [ ] 阅读 `python/packages/autogen-core/src/autogen_core/_cancellation_token.py`，理解取消信号如何传递到 future 和异步调用。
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
- [x] 能手画 `send_message` 路径：调用方 -> `AgentId` -> agent instance -> `@message_handler` -> 返回结果。
- [x] 能手画 `publish_message` 路径：调用方 -> `TopicId` -> subscriptions -> `AgentId` -> agent instance -> `@message_handler`。
- [ ] 理解 local runtime、distributed runtime 和跨语言协议定义之间的关系。

### 建议练习项目

- [x] 做一个研究助手 agent，能够通过工具收集信息。
- [ ] 加入上下文管理，让助手能够处理更长的对话。
- [ ] 加入 memory，让助手能够记住稳定的用户或项目事实。
- [x] 增加一个 reviewer agent。
- [ ] 把研究助手和 reviewer 组合成一个 team。
- [ ] 加入 handoff，让研究助手可以把 review 工作转交给 reviewer。
- [ ] 给 demo 加入 cancellation/timeout 入口，验证取消能传到模型或工具调用。
- [ ] 在项目中记录每个 AutoGen 组件各自负责什么。

### 推荐学习顺序

- [ ] 先跑通官方 quickstart，确认本地环境可用。
- [x] 阅读 `AssistantAgent`，抓住主控制流。
- [x] 完成工具调用 demo。
- [x] 增加 context 和 memory demo。
- [x] 做一个双 Agent team。
- [ ] 按 `core_basic.py`、`core_subscription.py`、`core_workbench.py`、`core_multi_*` 的顺序研究 Core runtime。

### 当前待学习清单

按现有正文覆盖情况看，已经完成的是 AgentChat 主链路、工具调用、`HandoffMessage`/Swarm、上下文策略、memory 注入、termination 机制，以及 Core Runtime 的 actor model、`send_message` 和 `publish_message` 两条主路径。

剩余待学习主要分四类：

- 样例应用：`python/samples/agentchat_fastapi`、`agentchat_streamlit`、`agentchat_chainlit`。
- 模型与工具底层接口：`_model_client.py`、`_types.py`、`tools/_base.py`、`tools/_workbench.py`。
- 自定义扩展实践：阅读 `BaseChatAgent` 实现，写一个非 LLM 自定义 agent，写一个直接适配第三方 SDK 的自定义 LLM agent。
- Core Runtime 深入：系统阅读 `_agent_runtime.py`、`_subscription.py`、`_routed_agent.py`、`_cancellation_token.py`，跑通 `python/lab_core/core_*` 样例，并补上 proto、distributed runtime 与跨语言协议的关系。

练习项目还剩：给研究助手加入上下文管理和长期 memory，把 researcher/reviewer 组合成 team，加入 handoff，增加 cancellation/timeout 入口，并整理每个 AutoGen 组件的职责边界。
