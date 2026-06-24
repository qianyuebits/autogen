#!/usr/bin/env python3
"""
Example 7: 使用有限模型上下文的助手代理示例

这个示例展示了如何使用BufferedChatCompletionContext，它只保留最后2条消息（1条用户+1条助手）。
当模型对可以处理的token数量有限制时，有限模型上下文非常有用。

使用方法：
    python example_7_bounded_model_context.py
"""

import asyncio

from autogen_agentchat.agents import AssistantAgent
from autogen_core.model_context import BufferedChatCompletionContext
from autogen_ext.models.openai import OpenAIChatCompletionClient


async def main() -> None:
    """主函数，创建带有有限模型上下文的助手代理并运行任务"""
    # 创建模型客户端
    model_client = OpenAIChatCompletionClient(
        model="gpt-4o-mini",
        # api_key = "your_openai_api_key"
    )

    # 创建只保留最后2条消息（1条用户+1条助手）的模型上下文
    model_context = BufferedChatCompletionContext(buffer_size=3)

    # 使用模型客户端和上下文创建AssistantAgent实例
    agent = AssistantAgent(
        name="assistant",
        model_client=model_client,
        model_context=model_context,
        system_message="You are a helpful assistant.",
    )

    # 运行第一个任务
    print("\n任务1:")
    result = await agent.run(task="Name two cities in North America.")
    print(result.messages[-1].content)  # type: ignore

    # 运行第二个任务
    print("\n任务2:")
    result = await agent.run(task="My favorite color is blue.")
    print(result.messages[-1].content)  # type: ignore

    # 运行第三个任务 - 由于上下文限制，代理应该不记得之前的问题
    print("\n任务3:")
    result = await agent.run(task="Did I ask you any question?")
    print(result.messages[-1].content)  # type: ignore


if __name__ == "__main__":
    # 运行异步主函数
    asyncio.run(main())