#!/usr/bin/env python3
"""
Example 5: 使用Model-Context Protocol (MCP)工作台的助手代理示例

这个示例演示了如何创建一个带有模型客户端和McpWorkbench的助手代理，
用于与Model-Context Protocol (MCP)服务器交互。

使用方法：
    python example_5_mcp_workbench.py
"""

import asyncio
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.ui import Console
from autogen_ext.models.openai import OpenAIChatCompletionClient
from autogen_ext.tools.mcp import StdioServerParams, McpWorkbench


async def main() -> None:
    """主函数，创建带有MCP工作台的助手代理并运行任务"""
    # 配置MCP服务器参数
    params = StdioServerParams(
        command="uvx",
        args=["mcp-server-fetch"],
        read_timeout_seconds=60,
    )

    # 使用async with管理MCP工作台的会话
    # 也可以使用`start()`和`stop()`方法来管理会话
    async with McpWorkbench(server_params=params) as workbench:
        # 创建模型客户端
        model_client = OpenAIChatCompletionClient(
            model="gpt-4.1-nano",
        )

        # 创建使用工作台的助手代理
        assistant = AssistantAgent(
            name="Assistant",
            model_client=model_client,
            workbench=workbench,
            reflect_on_tool_use=True,
        )

        # 运行任务，使用MCP工作台访问GitHub
        print("\nMCP工作台示例:")
        await Console(
            assistant.run_stream(task="Go to https://github.com/microsoft/autogen and tell me what you see.")
        )


if __name__ == "__main__":
    # 运行异步主函数
    asyncio.run(main())
