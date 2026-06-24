# AutoGen 多 Agent 编排源代码分析

## 1. 概述

AutoGen 是微软开发的用于构建多智能体 AI 应用的框架，其架构采用分层设计。本文将深入分析 AutoGen 的多 agent 编排机制，特别是 Swarm 团队模式的实现原理。

## 2. 项目架构概览

AutoGen 的核心分层架构：
- **Core API (`python/packages/autogen-core`)**: 底层核心，实现基于 CloudEvents 的异步消息传递、事件驱动智能体以及分布式运行时。
- **AgentChat API (`python/packages/autogen-agentchat`)**: 高层编排接口，提供更直观的 API 用于快速构建单智能体或多智能体工作流（如 Swarm, GroupChat）。
- **Extensions (`python/packages/autogen-ext`)**: 扩展库，包含具体的模型客户端和集成工具。

## 3. 核心组件详解

### 3.1 Team 抽象基类

Team 是所有团队编排的基类，定义在 `python/packages/autogen-agentchat/src/autogen_agentchat/base/_team.py`：

```python
class Team(ABC, TaskRunner, ComponentBase[BaseModel]):
    component_type = "team"

    @property
    @abstractmethod
    def name(self) -> str:
        """团队名称"""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        """团队描述"""
        ...

    @abstractmethod
    async def reset(self) -> None:
        """重置团队状态"""
        ...

    @abstractmethod
    async def pause(self) -> None:
        """暂停团队执行"""
        ...

    @abstractmethod
    async def resume(self) -> None:
        """恢复团队执行"""
        ...

    @abstractmethod
    async def save_state(self) -> Mapping[str, Any]:
        """保存团队状态"""
        ...

    @abstractmethod
    async def load_state(self, state: Mapping[str, Any]) -> None:
        """加载团队状态"""
        ...
```

### 3.2 BaseGroupChat 基类

`BaseGroupChat` 是所有群聊团队的基类，提供了核心的消息分发和运行时管理功能：

```python
class BaseGroupChat(Team, ABC, ComponentBase[BaseModel]):
    """群聊团队的基类

    在群聊团队中，参与者通过向所有其他参与者发布消息来共享上下文。
    """

    def __init__(
        self,
        name: str,
        description: str,
        participants: List[ChatAgent | Team],
        group_chat_manager_name: str,
        group_chat_manager_class: type[SequentialRoutedAgent],
        termination_condition: TerminationCondition | None = None,
        max_turns: int | None = None,
        runtime: AgentRuntime | None = None,
        custom_message_types: List[type[BaseAgentEvent | BaseChatMessage]] | None = None,
        emit_team_events: bool = False,
    ):
        # 初始化团队ID和主题类型
        self._team_id = str(uuid.uuid4())
        self._group_topic_type = f"group_topic_{self._team_id}"
        self._group_chat_manager_topic_type = f"{self._group_chat_manager_name}_{self._team_id}"
        self._participant_topic_types = [f"{participant.name}_{self._team_id}" for participant in participants]
        self._output_topic_type = f"output_topic_{self._team_id}"
```

## 4. Swarm 团队编排实现

### 4.1 Swarm 团队核心代码分析

Swarm 是基于 handoff 消息的群聊团队，其实现位于 `python/packages/autogen-agentchat/src/autogen_agentchat/teams/_group_chat/_swarm_group_chat.py`。

#### Swarm 类定义

```python
class Swarm(BaseGroupChat, Component[SwarmConfig]):
    """基于 handoff 消息选择下一个发言者的群聊团队

    参与者列表中的第一个参与者是初始发言者。
    下一个发言者基于当前发言者发送的 HandoffMessage 消息来选择。
    如果没有发送 handoff 消息，则当前发言者继续发言。
    """

    DEFAULT_NAME = "Swarm"
    DEFAULT_DESCRIPTION = "A team of agents."

    def __init__(
        self,
        participants: List[ChatAgent],
        *,
        name: str | None = None,
        description: str | None = None,
        termination_condition: TerminationCondition | None = None,
        max_turns: int | None = None,
        runtime: AgentRuntime | None = None,
        custom_message_types: List[type[BaseAgentEvent | BaseChatMessage]] | None = None,
        emit_team_events: bool = False,
    ) -> None:
        # 验证所有参与者都是 ChatAgent
        for participant in participants:
            if not isinstance(participant, ChatAgent):
                raise TypeError(f"Participant {participant} must be a ChatAgent.")

        super().__init__(
            name=name or self.DEFAULT_NAME,
            description=description or self.DEFAULT_DESCRIPTION,
            participants=[participant for participant in participants],
            group_chat_manager_name="SwarmGroupChatManager",
            group_chat_manager_class=SwarmGroupChatManager,
            termination_condition=termination_condition,
            max_turns=max_turns,
            runtime=runtime,
            custom_message_types=custom_message_types,
            emit_team_events=emit_team_events,
        )

        # 第一个参与者必须能够产生 handoff 消息
        first_participant = self._participants[0]
        assert isinstance(first_participant, ChatAgent)
        if HandoffMessage not in first_participant.produced_message_types:
            raise ValueError("The first participant must be able to produce a handoff messages.")
```

#### SwarmGroupChatManager 核心逻辑

```python
class SwarmGroupChatManager(BaseGroupChatManager):
    """仅基于 handoff 消息选择下一个发言者的群聊管理器"""

    def __init__(
        self,
        name: str,
        group_topic_type: str,
        output_topic_type: str,
        participant_topic_types: List[str],
        participant_names: List[str],
        participant_descriptions: List[str],
        output_message_queue: asyncio.Queue[BaseAgentEvent | BaseChatMessage | GroupChatTermination],
        termination_condition: TerminationCondition | None,
        max_turns: int | None,
        message_factory: MessageFactory,
        emit_team_events: bool,
    ) -> None:
        super().__init__(
            name,
            group_topic_type,
            output_topic_type,
            participant_topic_types,
            participant_names,
            participant_descriptions,
            output_message_queue,
            termination_condition,
            max_turns,
            message_factory,
            emit_team_events,
        )
        self._current_speaker = self._participant_names[0]

    async def select_speaker(self, thread: Sequence[BaseAgentEvent | BaseChatMessage]) -> List[str] | str:
        """基于 handoff 消息从参与者中选择发言者

        在消息线程中查找最后一个 handoff 消息来确定下一个发言者。
        """
        if len(thread) == 0:
            return [self._current_speaker]

        for message in reversed(thread):
            if isinstance(message, HandoffMessage):
                self._current_speaker = message.target
                assert self._current_speaker in self._participant_names
                return [self._current_speaker]

        return self._current_speaker
```

### 4.2 Handoff 消息机制

Handoff 消息是 Swarm 团队中 agent 之间协作的核心。让我们分析其实现：

#### Handoff 配置类

```python
class Handoff(BaseModel):
    """Handoff 配置"""

    target: str
    """要移交的目标 agent 名称"""

    description: str = Field(default="")
    """handoff 的描述，例如发生的条件和目标 agent 的能力"""

    name: str = Field(default="")
    """handoff 配置的名称"""

    message: str = Field(default="")
    """给目标 agent 的消息"""

    @property
    def handoff_tool(self) -> BaseTool[BaseModel, BaseModel]:
        """从这个 handoff 配置创建一个 handoff 工具"""

        def _handoff_tool() -> str:
            return self.message

        return FunctionTool(_handoff_tool, name=self.name, description=self.description, strict=True)
```

#### HandoffMessage 消息类型

```python
class HandoffMessage(BaseTextChatMessage):
    """请求将会话移交给另一个 agent 的消息"""

    target: str
    """要移交的目标 agent 名称"""

    context: List[LLMMessage] = []
    """传递给目标 agent 的模型上下文"""

    type: Literal["HandoffMessage"] = "HandoffMessage"
```

### 4.3 AssistantAgent 实现

AssistantAgent 是 Swarm 团队中最常用的 agent 类型，支持工具调用和 handoff：

```python
class AssistantAgent(BaseChatAgent, Component[AssistantAgentConfig]):
    """提供工具使用协助的 agent"""

    def __init__(
        self,
        name: str,
        model_client: ChatCompletionClient,
        *,
        tools: List[BaseTool[Any, Any] | Callable[..., Any] | Callable[..., Awaitable[Any]]] | None = None,
        workbench: Workbench | Sequence[Workbench] | None = None,
        handoffs: List[HandoffBase | str] | None = None,
        model_context: ChatCompletionContext | None = None,
        description: str = "An agent that provides assistance with ability to use tools.",
        system_message: str | None = "You are a helpful AI assistant...",
        model_client_stream: bool = False,
        reflect_on_tool_use: bool | None = None,
        max_tool_iterations: int = 1,
        tool_call_summary_format: str = "{result}",
        tool_call_summary_formatter: Callable[[FunctionCall, FunctionExecutionResult], str] | None = None,
        output_content_type: type[BaseModel] | None = None,
        output_content_type_format: str | None = None,
        memory: Sequence[Memory] | None = None,
        metadata: Dict[str, str] | None = None,
    ):
        # ... 初始化代码 ...

        # 初始化 handoff 工具
        self._handoff_tools: List[BaseTool[Any, Any]] = []
        self._handoffs: Dict[str, HandoffBase] = {}
        if handoffs is not None:
            for handoff in handoffs:
                if isinstance(handoff, str):
                    handoff = HandoffBase(target=handoff)
                if isinstance(handoff, HandoffBase):
                    self._handoff_tools.append(handoff.handoff_tool)
                    self._handoffs[handoff.name] = handoff
```

## 5. 示例代码分析：team_swarm.py

让我们通过实际示例来理解 Swarm 团队的工作原理。

### 5.1 示例代码结构

```python
from typing import Any, Dict, List
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.conditions import HandoffTermination, TextMentionTermination
from autogen_agentchat.messages import HandoffMessage
from autogen_agentchat.teams import Swarm
from autogen_agentchat.ui import Console
from autogen_ext.models.openai import OpenAIChatCompletionClient

# 定义工具函数
async def get_stock_data(symbol: str) -> Dict[str, Any]:
    """获取给定股票代码的市场数据"""
    return {"price": 180.25, "volume": 1000000, "pe_ratio": 65.4, "market_cap": "700B"}

async def get_news(query: str) -> List[Dict[str, str]]:
    """获取公司的最新新闻"""
    return [...]

# 初始化模型客户端
model_client = OpenAIChatCompletionClient(
    model="gpt-4o",
)

# 创建各个 agent
planner = AssistantAgent(
    "planner",
    model_client=model_client,
    handoffs=["financial_analyst", "news_analyst", "writer"],
    system_message="""You are a research planning coordinator...""",
)

financial_analyst = AssistantAgent(
    "financial_analyst",
    model_client=model_client,
    handoffs=["planner"],
    tools=[get_stock_data],
    system_message="""You are a financial analyst...""",
)

news_analyst = AssistantAgent(
    "news_analyst",
    model_client=model_client,
    handoffs=["planner"],
    tools=[get_news],
    system_message="""You are a news analyst...""",
)

writer = AssistantAgent(
    "writer",
    model_client=model_client,
    handoffs=["planner"],
    system_message="""You are a financial report writer...""",
)

async def main():
    # 定义终止条件
    text_termination = TextMentionTermination("TERMINATE")
    termination = text_termination

    # 创建 Swarm 团队
    research_team = Swarm(
        participants=[planner, financial_analyst, news_analyst, writer],
        termination_condition=termination
    )

    # 执行任务
    task = "Conduct market research for TSLA stock"
    await Console(research_team.run_stream(task=task))
    await model_client.close()

import asyncio
if __name__ == "__main__":
    asyncio.run(main())
```

### 5.2 协作流程分析

1. **初始化阶段**：
   - 创建四个专业化的 agent：planner、financial_analyst、news_analyst、writer
   - 每个 agent 配置了自己的 handoff 目标和工具
   - planner 作为第一个参与者，是初始发言者

2. **任务执行阶段**：
   - 用户提交任务："Conduct market research for TSLA stock"
   - Swarm 团队开始运行，planner 首先发言
   - planner 分析任务，决定将任务 handoff 给 financial_analyst
   - SwarmGroupChatManager 检测到 HandoffMessage，将下一个发言者设置为 financial_analyst
   - financial_analyst 使用 get_stock_data 工具获取股票数据
   - financial_analyst 完成分析后，handoff 回给 planner
   - planner 继续 handoff 给 news_analyst
   - news_analyst 使用 get_news 工具获取新闻
   - news_analyst 完成分析后，handoff 回给 planner
   - planner handoff 给 writer 来撰写最终报告
   - writer 完成报告后，handoff 回给 planner
   - planner 发送 TERMINATE，任务结束

## 6. 消息传递机制

### 6.1 消息类型层次结构

AutoGen 定义了清晰的消息类型层次，所有消息都定义在 `python/packages/autogen-agentchat/src/autogen_agentchat/messages.py`：

```
BaseMessage (抽象基类)
├── BaseChatMessage (用于 agent 间通信)
│   ├── BaseTextChatMessage (文本消息基类)
│   │   ├── TextMessage
│   │   ├── HandoffMessage
│   │   ├── ToolCallSummaryMessage
│   │   └── StopMessage
│   ├── StructuredMessage (结构化消息)
│   └── MultiModalMessage (多模态消息)
└── BaseAgentEvent (用于事件通知)
    ├── ToolCallRequestEvent
    ├── ToolCallExecutionEvent
    ├── ModelClientStreamingChunkEvent
    ├── ThoughtEvent
    ├── MemoryQueryEvent
    ├── UserInputRequestedEvent
    ├── SelectSpeakerEvent
    ├── SelectorEvent
    ├── CodeGenerationEvent
    └── CodeExecutionEvent
```

### 6.2 核心消息类型详解

#### 6.2.1 BaseMessage - 消息抽象基类

```python
class BaseMessage(BaseModel, ABC):
    """所有消息类型的抽象基类"""

    @abstractmethod
    def to_text(self) -> str:
        """将消息内容转换为纯文本表示，用于控制台渲染和条件检查"""
        ...

    def dump(self) -> Mapping[str, Any]:
        """将消息转换为 JSON 可序列化的字典"""
        return self.model_dump(mode="json")

    @classmethod
    def load(cls, data: Mapping[str, Any]) -> Self:
        """从 JSON 可序列化数据创建消息实例"""
        return cls.model_validate(data)
```

#### 6.2.2 BaseChatMessage - 聊天消息基类

用于 agent 之间的通信，agent 期望使用模型处理消息内容并返回另一个 BaseChatMessage 作为响应。

```python
class BaseChatMessage(BaseMessage, ABC):
    """聊天消息的抽象基类"""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    """唯一消息标识符"""

    source: str
    """发送此消息的 agent 名称"""

    models_usage: RequestUsage | None = None
    """产生此消息时的模型客户端使用情况"""

    metadata: Dict[str, str] = {}
    """消息的附加元数据"""

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    """消息创建时间"""

    @abstractmethod
    def to_model_text(self) -> str:
        """将消息内容转换为纯文本表示，用于创建模型输入"""
        ...

    @abstractmethod
    def to_model_message(self) -> UserMessage:
        """将消息内容转换为 UserMessage，用于模型客户端"""
        ...
```

#### 6.2.3 BaseTextChatMessage - 文本消息基类

所有纯文本消息的基类，提供了 to_text、to_model_text 和 to_model_message 方法的实现。

```python
class BaseTextChatMessage(BaseChatMessage, ABC):
    """所有纯文本 BaseChatMessage 类型的基类"""

    content: str
    """消息内容"""

    def to_text(self) -> str:
        return self.content

    def to_model_text(self) -> str:
        return self.content

    def to_model_message(self) -> UserMessage:
        return UserMessage(content=self.content, source=self.source)
```

#### 6.2.4 TextMessage - 文本消息

最基本的文本消息类型，用于传递纯文本内容。

```python
class TextMessage(BaseTextChatMessage):
    """纯文本内容的消息"""

    type: Literal["TextMessage"] = "TextMessage"
```

**使用场景**：agent 之间的常规文本对话、用户输入、agent 的最终回答等。

#### 6.2.5 HandoffMessage - 移交消息

请求将会话移交给另一个 agent 的消息，是 Swarm 团队协作的核心。

```python
class HandoffMessage(BaseTextChatMessage):
    """请求将会话移交给另一个 agent 的消息"""

    target: str
    """要移交的目标 agent 名称"""

    context: List[LLMMessage] = []
    """传递给目标 agent 的模型上下文"""

    type: Literal["HandoffMessage"] = "HandoffMessage"
```

**使用场景**：
- 当前 agent 完成任务后将控制权移交给下一个 agent
- 传递上下文信息给目标 agent
- 实现 agent 之间的灵活切换

#### 6.2.6 ToolCallSummaryMessage - 工具调用摘要消息

表示工具调用结果摘要的消息。

```python
class ToolCallSummaryMessage(BaseTextChatMessage):
    """表示工具调用结果摘要的消息"""

    type: Literal["ToolCallSummaryMessage"] = "ToolCallSummaryMessage"

    tool_calls: List[FunctionCall]
    """执行的工具调用"""

    results: List[FunctionExecutionResult]
    """工具调用的结果"""
```

**使用场景**：当 agent 调用工具后，返回工具调用的摘要信息，包含工具调用和对应的结果。

#### 6.2.7 StopMessage - 停止消息

请求停止对话的消息。

```python
class StopMessage(BaseTextChatMessage):
    """请求停止对话的消息"""

    type: Literal["StopMessage"] = "StopMessage"
```

**使用场景**：用于明确指示团队停止执行任务。

#### 6.2.8 StructuredMessage - 结构化消息

支持泛型内容类型的结构化消息，内容必须是 Pydantic BaseModel 的子类。

```python
class StructuredMessage(BaseChatMessage, Generic[StructuredContentType]):
    """具有未指定内容类型的 BaseChatMessage"""

    content: StructuredContentType
    """消息内容，必须是 Pydantic BaseModel 的子类"""

    format_string: Optional[str] = None
    """(实验性) 可选的格式字符串，用于将内容渲染为人类可读格式"""

    @computed_field
    def type(self) -> str:
        return self.__class__.__name__

    def to_text(self) -> str:
        if self.format_string is not None:
            return self.format_string.format(**self.content.model_dump())
        else:
            return self.content.model_dump_json()
```

**使用示例**：
```python
from pydantic import BaseModel
from autogen_agentchat.messages import StructuredMessage

class MyMessageContent(BaseModel):
    text: str
    number: int

message = StructuredMessage[MyMessageContent](
    content=MyMessageContent(text="Hello", number=42),
    source="agent1",
)
```

**使用场景**：需要传递结构化数据（如 JSON 对象）时使用，支持类型安全和验证。

#### 6.2.9 MultiModalMessage - 多模态消息

支持文本和图像的多模态消息。

```python
class MultiModalMessage(BaseChatMessage):
    """多模态消息"""

    content: List[str | Image]
    """消息内容，可以包含字符串和 Image 对象"""

    type: Literal["MultiModalMessage"] = "MultiModalMessage"

    def to_model_text(self, image_placeholder: str | None = "[image]") -> str:
        """将消息内容转换为纯文本表示，图像默认替换为占位符"""
        text = ""
        for c in self.content:
            if isinstance(c, str):
                text += c
            elif isinstance(c, Image):
                if image_placeholder is not None:
                    text += f" {image_placeholder}"
                else:
                    text += f" {c.to_base64()}"
        return text
```

**使用场景**：需要处理图像输入的场景，如视觉问答、图像分析等。

#### 6.2.10 BaseAgentEvent - 代理事件基类

用于向用户和应用程序发出可观察事件信号，不用于 agent 之间的通信。

```python
class BaseAgentEvent(BaseMessage, ABC):
    """代理事件的基类"""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    """唯一事件标识符"""

    source: str
    """发送此消息的 agent 名称"""

    models_usage: RequestUsage | None = None
    """产生此消息时的模型客户端使用情况"""

    metadata: Dict[str, str] = {}
    """消息的附加元数据"""

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    """消息创建时间"""
```

#### 6.2.11 ToolCallRequestEvent - 工具调用请求事件

表示请求使用工具的事件。

```python
class ToolCallRequestEvent(BaseAgentEvent):
    """表示请求使用工具的事件"""

    content: List[FunctionCall]
    """工具调用列表"""

    type: Literal["ToolCallRequestEvent"] = "ToolCallRequestEvent"

    def to_text(self) -> str:
        return str(self.content)
```

**使用场景**：当 agent 决定调用工具时发出此事件，用于日志记录和用户界面展示。

#### 6.2.12 ToolCallExecutionEvent - 工具调用执行事件

表示工具调用已执行的事件。

```python
class ToolCallExecutionEvent(BaseAgentEvent):
    """表示工具调用已执行的事件"""

    content: List[FunctionExecutionResult]
    """工具调用结果列表"""

    type: Literal["ToolCallExecutionEvent"] = "ToolCallExecutionEvent"

    def to_text(self) -> str:
        return str(self.content)
```

**使用场景**：工具执行完成后发出此事件，包含执行结果。

#### 6.2.13 ModelClientStreamingChunkEvent - 模型客户端流式分块事件

表示流式模式下模型客户端输出的文本分块。

```python
class ModelClientStreamingChunkEvent(BaseAgentEvent):
    """表示流式模式下模型客户端输出的文本分块"""

    content: str
    """来自模型客户端的字符串分块"""

    full_message_id: str | None = None
    """对分块后可能出现的完整消息的可选引用"""

    type: Literal["ModelClientStreamingChunkEvent"] = "ModelClientStreamingChunkEvent"

    def to_text(self) -> str:
        return self.content
```

**使用场景**：在流式输出模式下，实时显示模型生成的内容。

#### 6.2.14 ThoughtEvent - 思考事件

表示模型的思考过程，用于传达推理模型生成的推理标记。

```python
class ThoughtEvent(BaseAgentEvent):
    """表示模型的思考过程的事件

    用于传达推理模型生成的推理标记，或函数调用生成的额外文本内容。
    """

    content: str
    """模型的思考过程"""

    type: Literal["ThoughtEvent"] = "ThoughtEvent"

    def to_text(self) -> str:
        return self.content
```

**使用场景**：显示模型的推理过程，增强透明度和可解释性。

#### 6.2.15 MemoryQueryEvent - 记忆查询事件

表示记忆查询结果的事件。

```python
class MemoryQueryEvent(BaseAgentEvent):
    """表示记忆查询结果的事件"""

    content: List[MemoryContent]
    """记忆查询结果"""

    type: Literal["MemoryQueryEvent"] = "MemoryQueryEvent"

    def to_text(self) -> str:
        return str(self.content)
```

**使用场景**：当 agent 从记忆中检索信息时发出此事件。

#### 6.2.16 UserInputRequestedEvent - 用户输入请求事件

表示用户代理已请求用户输入的事件。

```python
class UserInputRequestedEvent(BaseAgentEvent):
    """表示用户代理已请求用户输入的事件

    在调用输入回调之前发布。
    """

    request_id: str
    """用户输入请求的标识符"""

    content: Literal[""] = ""
    """空内容，用于兼容期望 content 字段的消费者"""

    type: Literal["UserInputRequestedEvent"] = "UserInputRequestedEvent"

    def to_text(self) -> str:
        return str(self.content)
```

**使用场景**：在人机交互场景中，通知应用程序需要用户输入。

#### 6.2.17 SelectSpeakerEvent - 选择发言者事件

表示为对话选择发言者的事件。

```python
class SelectSpeakerEvent(BaseAgentEvent):
    """表示为对话选择发言者的事件"""

    content: List[str]
    """选中的发言者名称列表"""

    type: Literal["SelectSpeakerEvent"] = "SelectSpeakerEvent"

    def to_text(self) -> str:
        return str(self.content)
```

**使用场景**：在群聊团队中，当选择下一个发言者时发出此事件。

#### 6.2.18 SelectorEvent - 选择器事件

从 SelectorGroupChat 发出的事件。

```python
class SelectorEvent(BaseAgentEvent):
    """从 SelectorGroupChat 发出的事件"""

    content: str
    """事件内容"""

    type: Literal["SelectorEvent"] = "SelectorEvent"

    def to_text(self) -> str:
        return str(self.content)
```

**使用场景**：SelectorGroupChat 团队模式的专用事件。

#### 6.2.19 CodeGenerationEvent - 代码生成事件

表示代码生成事件。

```python
class CodeGenerationEvent(BaseAgentEvent):
    """表示代码生成事件"""

    retry_attempt: int
    """重试次数，0 表示第一次生成"""

    content: str
    """完整内容作为字符串"""

    code_blocks: List[CodeBlock]
    """内容中存在的代码块列表"""

    type: Literal["CodeGenerationEvent"] = "CodeGenerationEvent"

    def to_text(self) -> str:
        return self.content
```

**使用场景**：当 agent 生成代码时发出此事件，用于代码执行代理。

#### 6.2.20 CodeExecutionEvent - 代码执行事件

表示代码执行事件。

```python
class CodeExecutionEvent(BaseAgentEvent):
    """表示代码执行事件"""

    retry_attempt: int
    """重试次数，0 表示第一次执行"""

    result: CodeResult
    """代码执行结果"""

    type: Literal["CodeExecutionEvent"] = "CodeExecutionEvent"

    def to_text(self) -> str:
        return self.result.output
```

**使用场景**：代码执行完成后发出此事件，包含执行结果。

### 6.3 消息工厂

`MessageFactory` 负责消息的序列化和反序列化，支持动态注册新的消息类型：

```python
class MessageFactory:
    """用于从 JSON 可序列化字典创建消息的工厂"""

    def __init__(self) -> None:
        self._message_types: Dict[str, type[BaseAgentEvent | BaseChatMessage]] = {}
        # 注册所有内置消息类型
        self._message_types[TextMessage.__name__] = TextMessage
        self._message_types[MultiModalMessage.__name__] = MultiModalMessage
        self._message_types[StopMessage.__name__] = StopMessage
        self._message_types[ToolCallSummaryMessage.__name__] = ToolCallSummaryMessage
        self._message_types[HandoffMessage.__name__] = HandoffMessage
        # ... 更多消息类型

    def register(self, message_type: type[BaseAgentEvent | BaseChatMessage]) -> None:
        """向工厂注册新的消息类型"""
        if self.is_registered(message_type):
            raise ValueError(f"Message type {message_type} is already registered.")
        if not issubclass(message_type, BaseChatMessage) and not issubclass(message_type, BaseAgentEvent):
            raise ValueError(f"Message type {message_type} must be a subclass of BaseChatMessage or BaseAgentEvent.")
        class_name = message_type.__name__
        self._message_types[class_name] = message_type

    def create(self, data: Mapping[str, Any]) -> BaseAgentEvent | BaseChatMessage:
        """从 JSON 可序列化数据字典创建消息"""
        message_type = data.get("type")
        if message_type is None:
            raise ValueError("Field 'type' is required in the message data to recover the message type.")
        if message_type not in self._message_types:
            raise ValueError(f"Unknown message type: {message_type}")

        message_class = self._message_types[message_type]
        return message_class.load(data)
```

## 7. 状态管理

### 7.1 SwarmManagerState

Swarm 团队的状态管理：

```python
class SwarmManagerState(BaseModel):
    """Swarm 管理器的状态"""

    message_thread: List[Mapping[str, Any]]
    """消息线程"""

    current_turn: int
    """当前轮数"""

    current_speaker: str
    """当前发言者"""
```

### 7.2 状态保存与加载

```python
async def save_state(self) -> Mapping[str, Any]:
    state = SwarmManagerState(
        message_thread=[msg.dump() for msg in self._message_thread],
        current_turn=self._current_turn,
        current_speaker=self._current_speaker,
    )
    return state.model_dump()

async def load_state(self, state: Mapping[str, Any]) -> None:
    swarm_state = SwarmManagerState.model_validate(state)
    self._message_thread = [self._message_factory.create(message) for message in swarm_state.message_thread]
    self._current_turn = swarm_state.current_turn
    self._current_speaker = swarm_state.current_speaker
```

## 8. 终止条件

### 8.1 TextMentionTermination

```python
class TextMentionTermination(TerminationCondition):
    """当消息中提到特定文本时终止"""

    def __init__(self, text: str):
        self._text = text

    async def on_message(self, message: BaseAgentEvent | BaseChatMessage) -> bool:
        if isinstance(message, BaseChatMessage):
            return self._text in message.to_text()
        return False
```

### 8.2 HandoffTermination

```python
class HandoffTermination(TerminationCondition):
    """当 handoff 到特定目标时终止"""

    def __init__(self, target: str):
        self._target = target

    async def on_message(self, message: BaseAgentEvent | BaseChatMessage) -> bool:
        if isinstance(message, HandoffMessage):
            return message.target == self._target
        return False
```

## 9. 关键设计模式

### 9.1 组件化设计

所有核心组件都实现了 `Component` 接口，支持配置化：

```python
class Swarm(BaseGroupChat, Component[SwarmConfig]):
    component_config_schema = SwarmConfig
    component_provider_override = "autogen_agentchat.teams.Swarm"

    def _to_config(self) -> SwarmConfig:
        participants = [participant.dump_component() for participant in self._participants]
        termination_condition = self._termination_condition.dump_component() if self._termination_condition else None
        return SwarmConfig(
            name=self._name,
            description=self._description,
            participants=participants,
            termination_condition=termination_condition,
            max_turns=self._max_turns,
            emit_team_events=self._emit_team_events,
        )
```

### 9.2 事件驱动架构

基于 autogen-core 的事件驱动架构，使用主题订阅模式进行消息传递：

```python
# 每个参与者都有自己的主题类型
self._participant_topic_types = [f"{participant.name}_{self._team_id}" for participant in participants]

# 群聊主题用于广播
self._group_topic_type = f"group_topic_{self._team_id}"
```

## 10. 总结

AutoGen 的多 agent 编排框架具有以下核心特点：

1. **清晰的分层架构**：Core API 提供底层支持，AgentChat API 提供高层编排
2. **灵活的团队模式**：支持 Swarm、GroupChat、RoundRobinGroupChat 等多种团队模式
3. **基于 handoff 的协作**：Swarm 团队通过 HandoffMessage 实现 agent 间的灵活切换
4. **完善的消息体系**：
   - **聊天消息（BaseChatMessage）**：用于 agent 之间的通信，包括 TextMessage、HandoffMessage、ToolCallSummaryMessage、StopMessage、StructuredMessage、MultiModalMessage
   - **代理事件（BaseAgentEvent）**：用于向用户和应用程序发出可观察事件信号，包括 ToolCallRequestEvent、ToolCallExecutionEvent、ModelClientStreamingChunkEvent、ThoughtEvent、MemoryQueryEvent、UserInputRequestedEvent、SelectSpeakerEvent、SelectorEvent、CodeGenerationEvent、CodeExecutionEvent
   - 所有消息都支持序列化和反序列化，通过 MessageFactory 进行统一管理
5. **状态持久化**：支持团队状态的保存和加载
6. **可扩展的终止条件**：支持多种终止条件，可组合使用
7. **组件化设计**：所有核心组件都支持配置化，易于扩展和定制

通过 `team_swarm.py` 示例，我们可以看到如何将复杂的市场研究任务分解给不同的专业化 agent，通过 handoff 机制实现高效的协作。完善的消息系统使得 agent 之间的通信、工具调用、事件通知等都有了标准化的实现方式，这种设计使得构建复杂的多 agent 应用变得简单而灵活。
