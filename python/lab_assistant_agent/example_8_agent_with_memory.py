#!/usr/bin/env python3
"""
Example 8: 使用内存的助手代理示例

这个示例展示了如何使用基于列表的内存与助手代理。内存预加载了一些初始内容。
在底层，内存在进行推理之前用于更新模型上下文，使用Memory.update_context方法。

使用方法：
    python example_8_agent_with_memory.py
"""

import asyncio

from autogen_agentchat.agents import AssistantAgent
from autogen_core.memory import ListMemory, MemoryContent
from autogen_ext.models.openai import OpenAIChatCompletionClient


async def main() -> None:
    """主函数，创建带有内存的助手代理并运行任务"""
    # 创建模型客户端
    model_client = OpenAIChatCompletionClient(
        model="gpt-4o-mini",
        # api_key = "your_openai_api_key"
    )

    # 创建基于列表的内存并添加一些初始内容
    memory = ListMemory()
    await memory.add(MemoryContent(content="User likes pizza.", mime_type="text/plain"))
    await memory.add(MemoryContent(content="User dislikes cheese.", mime_type="text/plain"))

    # 使用模型客户端和内存创建AssistantAgent实例
    agent = AssistantAgent(
        name="assistant",
        model_client=model_client,
        memory=[memory],  # 注册内存
        system_message="You are a helpful assistant.",
    )

    # 运行任务 - 代理应该使用内存中的信息来生成响应
    print("\n使用内存的示例:")
    result = await agent.run(task="What is a good dinner idea?")
    print(result.messages[-1].content)  # type: ignore


if __name__ == "__main__":
    # 运行异步主函数
    asyncio.run(main())