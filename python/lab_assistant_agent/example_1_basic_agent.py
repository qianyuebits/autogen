#!/usr/bin/env python3
"""
Example 1: 基本助手代理示例

这个示例演示了如何创建一个简单的助手代理，使用模型客户端生成对简单任务的响应。

使用方法：
    python example_1_basic_agent.py
"""

import asyncio
from autogen_ext.models.openai import OpenAIChatCompletionClient
from autogen_agentchat.agents import AssistantAgent


async def main() -> None:
    """主函数，创建助手代理并运行任务"""
    # 创建模型客户端
    # 注意：如果需要API密钥，可以取消下面的注释并添加你的OpenAI API密钥
    model_client = OpenAIChatCompletionClient(
        model="gpt-4.1-nano",
    )

    # 创建助手代理
    agent = AssistantAgent(name="assistant", model_client=model_client)

    # Use an async function and asyncio.run() in a script.
    async for message in agent.run_stream(task="Name two cities in South America"):  # type: ignore
        print(message)


if __name__ == "__main__":
    # 运行异步主函数
    asyncio.run(main())
