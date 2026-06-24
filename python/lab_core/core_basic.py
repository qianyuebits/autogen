from dataclasses import dataclass
import asyncio

from autogen_core import AgentId, MessageContext, RoutedAgent, message_handler, SingleThreadedAgentRuntime

########## 定义 Agent
@dataclass
class MyMessageType:
    content: str

@dataclass
class TextMessage:
    content: str
    source: str

@dataclass
class ImageMessage:
    url: str
    source: str

class MyAgent(RoutedAgent):
    def __init__(self) -> None:
        super().__init__("MyAgent")
        print(f"new instance")

    @message_handler
    async def handle_my_message_type(self, message: MyMessageType, ctx: MessageContext) -> None:
        print(f"{self.id.type} received message: {message.content}, {self._id}")


from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.messages import TextMessage
from autogen_ext.models.openai import OpenAIChatCompletionClient

######## 用 RoutedAgent 包装 ChatAgent
class MyAssistant(RoutedAgent):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        model_client = OpenAIChatCompletionClient(model="gpt-4.1-nano")
        self._delegate = AssistantAgent(name, model_client=model_client)

    @message_handler
    async def handle_my_message_type(self, message: MyMessageType, ctx: MessageContext) -> None:
        print(f"{self.id.type} received message: {message.content}")
        response = await self._delegate.on_messages(
            [TextMessage(content=message.content, source="user")], ctx.cancellation_token
        )
        print(f"{self.id.type} responded: {response.chat_message}")

    # 按类型路由消息
    @message_handler
    async def on_text_message(self, message: TextMessage, ctx: MessageContext) -> None:
        print(f"Hello, {message.source}, you said {message.content}!")

    @message_handler
    async def on_image_message(self, message: ImageMessage, ctx: MessageContext) -> None:
        print(f"Hello, {message.source}, you sent me {message.url}!")

async def main() -> None:
    runtime = SingleThreadedAgentRuntime()
    # 将 Agent Type（由一个字符串唯一标识）与一个工厂函数关联起来，该工厂函数会创建给定类的代理类型实例。工厂函数用于在需要时自动创建代理实例。
    await MyAgent.register(runtime, "my_agent", lambda: MyAgent())
    await MyAssistant.register(runtime, "my_assistant", lambda: MyAssistant("my_assistant"))
    runtime.start()  # Start processing messages in the background.
    # 注册代理类型后，我们可以使用 AgentId 向代理实例发送直接消息。运行时会在首次向该实例发送消息时创建该实例。
    # 创建时会根据 Agent Type 来决定使用哪个工厂函数，同时这个 Agent Id 会作为 Agent 的唯一标识符。
    await runtime.send_message(MyMessageType("Hello, World!"), AgentId("my_agent", "default"))
    await runtime.send_message(MyMessageType("Hello, World!"), AgentId("my_agent", "default"))
    await runtime.stop()  # Stop processing messages in the background.

if __name__ == "__main__":
    # 运行异步主函数
    asyncio.run(main())