#!/usr/bin/env python3
"""
Example 9: 使用o1-mini模型的助手代理示例

这个示例展示了如何使用o1-mini模型与助手代理。

注意：o1-preview和o1-mini模型不支持系统消息和函数调用。因此，system_message应设置为None，
并且不应设置tools和handoffs。

使用方法：
    python example_9_o1_mini_model.py
"""

import asyncio
from autogen_ext.models.openai import OpenAIChatCompletionClient
from autogen_agentchat.agents import AssistantAgent


async def main() -> None:
    """主函数，创建使用o1-mini模型的助手代理并运行任务"""
    # 创建使用o1-mini模型的客户端
    model_client = OpenAIChatCompletionClient(
        model="o1-mini",
        # api_key = "your_openai_api_key"
    )

    # 创建助手代理 - o1系列模型不支持系统消息
    agent = AssistantAgent(name="assistant", model_client=model_client, system_message=None)

    # 运行任务
    print("\no1-mini模型示例:")
    result = await agent.run(task="What is the capital of France?")
    print(result.messages[-1].content)  # type: ignore


if __name__ == "__main__":
    # 运行异步主函数
    asyncio.run(main())