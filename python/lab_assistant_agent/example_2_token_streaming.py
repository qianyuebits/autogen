#!/usr/bin/env python3
"""
Example 2: 模型客户端令牌流式传输示例

这个示例演示了如何创建一个启用令牌流式传输的助手代理，使用model_client_stream=True参数。

使用方法：
    python example_2_token_streaming.py
"""

import asyncio
from autogen_ext.models.openai import OpenAIChatCompletionClient
from autogen_agentchat.agents import AssistantAgent


async def main() -> None:
    """主函数，创建支持流式传输的助手代理并运行任务"""
    # 创建模型客户端
    model_client = OpenAIChatCompletionClient(
        model="gpt-4.1-nano",
        # api_key = "your_openai_api_key"
    )

    # 创建启用流式传输的助手代理
    agent = AssistantAgent(
        name="assistant",
        model_client=model_client,
        model_client_stream=True,  # 启用流式传输
    )

    # 获取流式传输的响应
    stream = agent.run_stream(task="Name two cities in North America.")

    # 异步迭代并打印每个流式消息
    print("\n流式响应:")
    async for message in stream:
        print(message)


if __name__ == "__main__":
    # 运行异步主函数
    asyncio.run(main())