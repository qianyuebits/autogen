from openai import OpenAI

client = OpenAI()

# Step 1: 定义 tool (function)
tools = [
    {
        "type": "function",
        "function": {
            "name": "add",
            "description": "Add two numbers together",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "number"},
                    "b": {"type": "number"},
                },
                "required": ["a", "b"]
            },
        },
    }
]

# Step 2: 用户提问，让模型决定是否调用工具
resp = client.chat.completions.create(
    model="gpt-4.1",
    messages=[
        {"role": "user", "content": "请帮我计算 17 + 25"}
    ],
    tools=tools,
    tool_choice="auto",  # 让模型自动决定是否调用工具
)

print("=== 模型返回 ===")
print(resp)

# Step 3: 检查工具调用
tool_call = resp.choices[0].message.tool_calls[0]
name = tool_call.function.name
args = eval(tool_call.function.arguments)

# Step 4: 在本地执行工具逻辑
def add(a, b):
    return a + b

result = add(**args)

# Step 5: 把工具结果继续发给模型
final_resp = client.chat.completions.create(
    model="gpt-4.1",
    messages=[
        {"role": "user", "content": "请帮我计算 17 + 25"},
        resp.choices[0].message,                     # 上一步的模型消息（含 tool_call）
        {
            "role": "tool",
            "tool_call_id": tool_call.id,
            "content": str(result),
        },
    ]
)

print("=== 最终回答 ===")
print(final_resp.choices[0].message["content"])
