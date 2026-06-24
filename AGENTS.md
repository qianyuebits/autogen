# AutoGen 项目架构概览 (AGENTS.md)

本文档旨在帮助开发者和 AI 智能体快速理解 AutoGen 项目的架构、代码规范及开发流程。

## 1. 项目概览
AutoGen 是一个用于构建多智能体 AI 应用的框架。其架构采用分层设计，以支持不同抽象层次的开发：

- **Core API (`python/packages/autogen-core`)**: 底层核心，实现基于 CloudEvents 的异步消息传递、事件驱动智能体以及分布式运行时。
- **AgentChat API (`python/packages/autogen-agentchat`)**: 高层编排接口，提供更直观的 API 用于快速构建单智能体或多智能体工作流（如 Swarm, GroupChat）。
- **Extensions (`python/packages/autogen-ext`)**: 扩展库，包含具体的模型客户端（OpenAI, Gemini, Anthropic 等）和集成工具（MCP, 代码执行等）。
- **AutoGen Studio**: 可视化 IDE，用于无代码或低代码构建智能体工作流。
- **.NET 支持**: 提供跨语言支持，包含新旧两套包（`AutoGen.*` 和事件驱动的 `Microsoft.AutoGen.*`）。

## 2. 构建与命令
项目主要使用 `uv` 进行依赖管理和工作区配置（针对 Python 部分）。

### Python 环境准备
```bash
# 进入 python 目录
cd python
# 同步依赖并安装所有扩展
uv sync --all-extras
# 激活虚拟环境
source .venv/bin/activate
```

### 常用开发命令
- **一键检查**: `poe check` (运行格式化、代码检查和测试)
- **代码格式化**: `poe format`
- **代码检查**: `poe lint`
- **类型检查**: `poe mypy` 和 `poe pyright`
- **文档构建**: `poe docs-build`

## 3. 代码风格
- **文档字符串**: 遵循 [Google Style](https://google.github.io/styleguide/pyguide.html#38-comments-and-docstrings) 布局，并使用 Sphinx RST 格式。
- **版本标注**: 新增或修改 API 时需使用 `.. versionadded:: vX.X.X` 或 `.. versionchanged:: vX.X.X` 标注。
- **命名规范**: 遵循标准 Python PEP 8 规范，.NET 部分遵循 C# 命名规范。
- **类型提示**: 必须为所有公共 API 提供准确的类型标注。

## 4. 测试规范
- **框架**: 使用 `pytest`。
- **最佳实践**:
    - 使用 Fixtures 进行依赖注入。
    - 使用 Mock 模拟外部服务。
    - **LLM 模拟**: 使用 `autogen_ext.models.replay.ReplayChatCompletionClient` 模拟模型响应，避免产生实际费用。
    - **条件跳过**: 对于需要 API Key 的集成测试，使用 `pytest.mark.skipif` 在环境缺失时自动跳过。
- **覆盖率**: 新提交的代码不应降低现有的测试覆盖率百分比。

## 5. 安全准则
- **漏洞报告**: 严禁通过 GitHub Issues 公开报告安全漏洞。请通过 [Microsoft 安全响应中心 (MSRC)](https://msrc.microsoft.com/create-report) 提交。
- **数据保护**: 确保在代码和日志中不硬编码、不泄露任何 API 密钥或敏感凭据。
- **双重认证**: 建议所有参与开发的成员开启 GitHub 2FA。

## 6. 配置管理
- **环境变量**: 核心配置（如 `OPENAI_API_KEY`, `AZURE_OPENAI_API_KEY`）通过环境变量读取。
- **包管理**: 所有 `autogen-*` 包通常同步版本号。
- **uv 工作区**: `python/` 目录下作为一个统一的 uv workspace 管理所有子包。

---
*注意：本文件由 AI 辅助生成，旨在提高协作效率。详细信息请参考项目根目录下的 README.md 和 CONTRIBUTING.md。*
