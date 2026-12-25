import json

from fastapi import HTTPException

from llm.groq.groq_client import groq_client
from tools.definitions import TOOLS
from tools.time_tools import get_current_time


MODEL = "openai/gpt-oss-20b"
MAX_ROUNDS = 5

TOOL_REGISTRY = {
    "get_current_time": get_current_time
}


def execute_tool(name: str, arguments: str) -> str:
    function = TOOL_REGISTRY.get(name)

    if function is None:
        return json.dumps({"error": "Unknown tool"})

    try:
        args = json.loads(arguments or "{}")
    except json.JSONDecodeError:
        return json.dumps({"error": "Invalid JSON arguments"})

    # The current time tool accepts no arguments.
    if args != {}:
        return json.dumps({"error": "Unexpected arguments"})

    result = function()

    return str(result)


def generate_reply(messages: list[dict]) -> str:
    messages = messages.copy()

    for _ in range(MAX_ROUNDS):

        response = groq_client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
        )

        message = response.choices[0].message

        # Return the final answer if no tool is requested.
        if not message.tool_calls:
            if not message.content:
                raise HTTPException(
                    status_code=502,
                    detail="The model returned an empty response."
                )

            return message.content

        # Record the assistant's tool request.
        messages.append({
            "role": "assistant",
            "content": message.content,
            "tool_calls": [
                {
                    "id": call.id,
                    "type": "function",
                    "function": {
                        "name": call.function.name,
                        "arguments": call.function.arguments
                    }
                }
                for call in message.tool_calls
            ]
        })

        # Execute each requested tool.
        for call in message.tool_calls:

            result = execute_tool(
                name=call.function.name,
                arguments=call.function.arguments
            )

            # Return the tool result to the model.
            messages.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": result
            })

    raise HTTPException(
        status_code=502,
        detail="Maximum tool-calling rounds exceeded."
    )