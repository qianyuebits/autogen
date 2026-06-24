#!/usr/bin/env python3

from io import BytesIO

import PIL
import requests
from autogen_agentchat.messages import MultiModalMessage
from autogen_core import Image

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

    # Create a multi-modal message with random image and text.
    pil_image = PIL.Image.open(BytesIO(requests.get("https://picsum.photos/300/200").content))
    img = Image(pil_image)
    multi_modal_message = MultiModalMessage(content=["Can you describe the content of this image?", img], source="user")
    img
    # 运行任务并获取结果
    result = await agent.run(task=multi_modal_message)

    # 打印结果
    print("\n任务结果:")
    print(result)


if __name__ == "__main__":
    # 运行异步主函数
    asyncio.run(main())
