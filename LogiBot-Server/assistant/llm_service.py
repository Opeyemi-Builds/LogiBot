import json
from fastapi import HTTPException

from llm.groq.groq_client import groq_client
from tools.definitions import MODEL, TOOLS, TOOL_MAP


def generate_reply(messages: list[dict], max_rounds: int = 12) -> str:
    working_messages = list(messages)

    for _ in range(max_rounds):
        response = groq_client.chat.completions.create(
            model=MODEL,
            messages=working_messages,
            temperature=1,
            max_completion_tokens=4096,
            top_p=1,
            stream=False,
            stop=None,
            tool_choice="auto",
            tools=TOOLS,
        )

        choice = response.choices[0]
        message = choice.message
        tool_calls = message.tool_calls

        print(
            "DEBUG:",
            choice.finish_reason,
            "tool_calls:",
            bool(tool_calls),
            "content:",
            repr(message.content),
        )

        if not tool_calls:
            if not message.content:
                raise HTTPException(
                    status_code=502,
                    detail="The model returned an empty response.",
                )
            return message.content

        working_messages.append(message.model_dump(exclude_none=True))

        for tc in tool_calls:
            fn_name = tc.function.name
            try:
                fn_args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError as exc:
                result = {"error": f"Invalid tool JSON arguments: {exc}"}
            else:
                fn = TOOL_MAP.get(fn_name)
                if not fn:
                    result = {"error": f"Unknown tool: {fn_name}"}
                else:
                    try:
                        result = fn(**fn_args)
                    except Exception as exc:
                        result = {"error": str(exc)}

            working_messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(result),
                }
            )
            print("TOOL CALL:", fn_name, fn_args, "-> RESULT:", result)


    raise HTTPException(
        status_code=502,
        detail="Exceeded maximum tool-calling rounds.",
    )
