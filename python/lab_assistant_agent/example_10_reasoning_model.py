#!/usr/bin/env python3
"""
Example 10: 使用推理模型和自定义模型上下文的助手代理示例

这个示例展示了如何使用推理模型（DeepSeek R1）与助手代理。
模型上下文用于从助手消息中过滤掉思考字段。

使用方法：
    python example_10_reasoning_model.py
"""

import asyncio
from typing import List

from autogen_agentchat.agents import AssistantAgent
from autogen_core.model_context import UnboundedChatCompletionContext
from autogen_core.models import AssistantMessage, LLMMessage, ModelFamily
from autogen_ext.models.ollama import OllamaChatCompletionClient


class ReasoningModelContext(UnboundedChatCompletionContext):
    """推理模型的模型上下文"""

    async def get_messages(self) -> List[LLMMessage]:
        """获取消息，过滤掉AssistantMessage中的thought字段"""
        messages = await super().get_messages()
        # 过滤掉AssistantMessage中的thought字段
        messages_out: List[LLMMessage] = []
        for message in messages:
            if isinstance(message, AssistantMessage):
                message.thought = None
            messages_out.append(message)
        return messages_out


# 创建本地Ollama上托管的DeepSeek R1模型客户端实例
model_client = OllamaChatCompletionClient(
    model="deepseek-r1:8b",
    model_info={
        "vision": False,
        "function_calling": False,
        "json_output": False,
        "family": ModelFamily.R1,
        "structured_output": True,
    },
)

# 创建助手代理，使用自定义模型上下文
agent = AssistantAgent(
    "reasoning_agent",
    model_client=model_client,
    model_context=ReasoningModelContext(),  # 使用自定义模型上下文
)


async def run_reasoning_agent() -> None:
    """运行推理代理"""
    print("\n推理模型示例:")
    result = await agent.run(task="What is the capital of France?")
    print(result)


if __name__ == "__main__":
    # 运行异步主函数
    asyncio.run(run_reasoning_agent())