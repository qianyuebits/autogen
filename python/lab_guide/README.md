# AssistantAgent 示例集

本目录包含从 `_assistant_agent.py` 文件中提取的所有示例代码，每个示例都已独立成文件，方便单独运行和调试。

## 示例列表

1. **基础助手代理** (`example_1_basic_agent.py`)
   - 创建简单的助手代理并生成响应

2. **令牌流式传输** (`example_2_token_streaming.py`)
   - 启用模型响应的流式传输

3. **使用工具的代理** (`example_3_agent_with_tools.py`)
   - 为代理添加自定义工具函数

4. **多轮工具调用** (`example_4_max_tool_iterations.py`)
   - 配置代理进行多次顺序工具调用

5. **MCP工作台集成** (`example_5_mcp_workbench.py`)
   - 使用Model-Context Protocol工作台与外部服务交互

6. **结构化输出** (`example_6_structured_output.py`)
   - 配置代理返回结构化的JSON输出

7. **有限模型上下文** (`example_7_bounded_model_context.py`)
   - 限制模型上下文大小以管理token使用

8. **代理内存** (`example_8_agent_with_memory.py`)
   - 为代理添加内存功能以记住用户偏好

9. **o1-mini模型** (`example_9_o1_mini_model.py`)
   - 使用OpenAI的o1-mini推理模型

10. **推理模型与自定义上下文** (`example_10_reasoning_model.py`)
    - 使用DeepSeek R1等推理模型和自定义上下文处理器

## 运行说明

### 前置条件

1. 确保已正确安装autogen相关包
2. 对于使用OpenAI模型的示例，可能需要配置API密钥

### 运行单个示例

```bash
# 在示例文件所在目录运行
cd /Users/bytedance/Documents/autogen/python/my_agent_example

# 运行特定示例
python example_1_basic_agent.py
```

### API密钥配置

对于需要API密钥的示例，您可以：

1. 直接在代码中取消注释并添加API密钥
2. 设置环境变量（推荐）：

```bash
# 设置环境变量
set OPENAI_API_KEY=your_api_key_here
# 或者在zsh/bash中
# export OPENAI_API_KEY=your_api_key_here

# 然后运行示例
python example_1_basic_agent.py
```

## 注意事项

1. 某些示例（如`example_5_mcp_workbench.py`）可能需要额外的依赖
2. `example_10_reasoning_model.py`需要在本地运行Ollama和DeepSeek R1模型
3. 对于`example_9_o1_mini_model.py`，请注意o1系列模型不支持系统消息和函数调用

## 调试技巧

1. 可以在每个示例中添加更多的打印语句来查看中间结果
2. 对于流式传输示例，可以修改代码以更清晰地显示流式输出
3. 如果遇到API相关错误，请检查网络连接和API密钥是否正确配置