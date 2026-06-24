#!/usr/bin/env python3
"""
Example 3: 使用工具的助手代理示例

这个示例演示了如何创建一个带有工具的助手代理。工具是一个简单的函数，返回当前时间。
在底层，函数被包装在FunctionTool中，并与代理的模型客户端一起使用。
函数的文档字符串用作工具描述，函数名称用作工具名称，函数签名（包括类型提示）用作工具参数。🔥 怎么实现的？

使用方法：
    python example_3_agent_with_tools.py
"""

import asyncio
from autogen_ext.models.openai import OpenAIChatCompletionClient
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.ui import Console


def get_current_time() -> str:
    """获取当前时间的工具函数"""
    return "The current time is 12:00 PM."


async def main() -> None:
    """主函数，创建带有工具的助手代理并运行任务"""
    # 创建模型客户端
    model_client = OpenAIChatCompletionClient(
        model="gpt-4.1-nano",
    )

    # 创建带有工具的助手代理
    agent = AssistantAgent(
        name="assistant",
        model_client=model_client,
        tools=[get_current_time],  # 注册工具函数
    )

    # 使用Console显示流式响应
    print("\n使用工具的响应:")
    await Console(agent.run_stream(task="What is the current time?"), output_stats=True)


if __name__ == "__main__":
    # 运行异步主函数
    asyncio.run(main())
