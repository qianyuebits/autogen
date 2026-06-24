#!/usr/bin/env python3
"""
Example 4: 使用max_tool_iterations参数的助手代理示例

这个示例演示了如何使用max_tool_iterations参数控制代理在单次运行中可以执行工具调用的次数。
当你希望代理执行多个顺序的工具操作以达到目标时，这很有用。

使用方法：
    python example_4_max_tool_iterations.py
"""

import asyncio
from autogen_ext.models.openai import OpenAIChatCompletionClient
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.ui import Console


# 全局计数器状态
counter = 0


def increment_counter() -> str:
    """将计数器加1并返回当前值"""
    global counter
    counter += 1
    return f"Counter incremented to: {counter}"


def get_counter() -> str:
    """获取当前计数器值"""
    global counter
    return f"Current counter value: {counter}"


async def main() -> None:
    """主函数，创建带有max_tool_iterations设置的助手代理并运行任务"""
    # 创建模型客户端
    model_client = OpenAIChatCompletionClient(
        model="gpt-4.1-nano",
    )

    # 创建带有max_tool_iterations=5的代理，允许进行多次工具调用
    agent = AssistantAgent(
        name="assistant",
        model_client=model_client,
        tools=[increment_counter, get_counter],
        max_tool_iterations=5,  # 允许最多5次工具调用迭代
        reflect_on_tool_use=True,  # 工具调用后获取最终摘要
    )

    # 运行任务，要求代理将计数器增加3次，然后报告最终值
    print("\n多轮工具调用示例:")
    await Console(agent.run_stream(task="Increment the counter 3 times and then tell me the final value."))


if __name__ == "__main__":
    # 运行异步主函数
    asyncio.run(main())
