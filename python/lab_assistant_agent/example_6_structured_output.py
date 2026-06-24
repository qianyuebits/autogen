#!/usr/bin/env python3
"""
Example 6: 使用结构化输出和工具的助手代理示例

这个示例演示了如何创建一个带有结构化输出配置的助手代理和工具。
注意：需要使用FunctionTool创建工具，并且structured output模式需要设置strict=True。
由于模型配置为使用结构化输出，输出反射响应将是JSON格式的字符串。

使用方法：
    python example_6_structured_output.py
"""

import asyncio
from typing import Literal

from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.ui import Console
from autogen_core.tools import FunctionTool
from autogen_ext.models.openai import OpenAIChatCompletionClient
from pydantic import BaseModel


# 定义结构化输出格式
class AgentResponse(BaseModel):
    thoughts: str
    response: Literal["happy", "sad", "neutral"]


# 定义要作为工具调用的函数
def sentiment_analysis(text: str) -> str:
    """给定文本，返回情感分析结果"""
    return "happy" if "happy" in text else "sad" if "sad" in text else "neutral"


# 使用strict=True创建FunctionTool实例，这在结构化输出模式下是必需的
tool = FunctionTool(sentiment_analysis, description="Sentiment Analysis", strict=True)

# 创建支持结构化输出的OpenAIChatCompletionClient实例
model_client = OpenAIChatCompletionClient(
    model="gpt-4.1-nano",
)

# 创建使用工具和模型客户端的AssistantAgent实例
agent = AssistantAgent(
    name="assistant",
    model_client=model_client,
    tools=[tool],
    system_message="Use the tool to analyze sentiment.",
    output_content_type=AgentResponse,  # 设置结构化输出类型
)


async def main() -> None:
    """主函数，运行结构化输出代理示例"""
    # 获取流式响应
    stream = agent.run_stream(task="I am happy today!")

    # 使用Console显示响应
    print("\n结构化输出示例:")
    await Console(stream)


if __name__ == "__main__":
    # 运行异步主函数
    asyncio.run(main())
