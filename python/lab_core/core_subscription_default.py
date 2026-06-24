import asyncio
from dataclasses import dataclass
from autogen_core import RoutedAgent, message_handler, MessageContext, RoutedAgent, SingleThreadedAgentRuntime, DefaultTopicId, default_subscription, type_subscription

@dataclass
class Message:
    content: str

# default_subscription() is for creating a type subscription that subscribes to the default topic. We can simplify
@default_subscription
class BroadcastingAgentDefaultTopic(RoutedAgent):
    @message_handler
    async def on_my_message(self, message: Message, ctx: MessageContext) -> None:
        # Publish a message to all agents in the same namespace.
        await self.publish_message(
            Message("Publishing a message from broadcasting agent!"),
            # DefaultTopicId is for creating a topic that uses "default" as the default value for the topic type
            # and the publishing agent’s key as the default value for the topic source.
            topic_id=DefaultTopicId(),
        )

@type_subscription(topic_type="default")
class ReceivingAgent(RoutedAgent):
    @message_handler
    async def on_my_message(self, message: Message, ctx: MessageContext) -> None:
        print(f"Received a message: {message.content}")

async def main() -> None:
    runtime = SingleThreadedAgentRuntime()
    await BroadcastingAgentDefaultTopic.register(
        runtime, "broadcasting_agent", lambda: BroadcastingAgentDefaultTopic("Broadcasting Agent")
    )
    await ReceivingAgent.register(runtime, "receiving_agent", lambda: ReceivingAgent("Receiving Agent"))
    runtime.start()
    await runtime.publish_message(Message("Hello, World! From the runtime!"), topic_id=DefaultTopicId())
    await runtime.stop_when_idle()

if __name__ == "__main__":
    # 运行异步主函数
    asyncio.run(main())