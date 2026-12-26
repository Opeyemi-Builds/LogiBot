import json
from fastapi import HTTPException
from groq import BadRequestError, RateLimitError
from llm.groq.groq_client import groq_client
from tools.definitions import MODEL, TOOLS, TOOL_MAP

LOCAL_TOOLS = [t for t in TOOLS if t.get("type") == "function"]

TOOL_KEYWORDS = (
    "calendar", "schedule", "event", "meeting", "remind", "appointment",
    "drive", "file", "doc", "folder", "sheet", "upload", "read",
    "email", "gmail", "mail", "inbox", "draft", "unread", "send",
    "search", "weather", "news", "latest", "today", "tomorrow", "match",
    "calculate", "code", "run",
)


def _needs_tools(messages: list[dict]) -> bool:
    last_user = next(
        (m.get("content", "") for m in reversed(messages) if m.get("role") == "user"),
        "",
    ).lower()
    return any(k in last_user for k in TOOL_KEYWORDS)


def _call_groq(messages: list[dict], tools: list[dict]):
    kwargs = {
        "model": MODEL,
        "messages": messages,
        "temperature": 1,
        "max_completion_tokens": 512,
        "top_p": 1,
        "stream": False,
        "stop": None,
    }
    if tools:
        kwargs["tools"] = tools
        kwargs["tool_choice"] = "auto"

    return groq_client.chat.completions.create(**kwargs)


def generate_reply(messages: list[dict], max_rounds: int = 8) -> str:
    working_messages = list(messages)
    active_tools = TOOLS if _needs_tools(working_messages) else []

    for _ in range(max_rounds):
        try:
            response = _call_groq(working_messages, active_tools)
        except RateLimitError:
            raise HTTPException(
                status_code=429,
                detail="Groq rate limit reached. Please wait a moment and try again.",
            )
        except BadRequestError as exc:
            err_text = str(exc)
            if active_tools is TOOLS and (
                "browser_search" in err_text or "tool_use_failed" in err_text
            ):
                active_tools = LOCAL_TOOLS
                try:
                    response = _call_groq(working_messages, active_tools)
                except RateLimitError:
                    raise HTTPException(
                        status_code=429,
                        detail="Groq rate limit reached during fallback. Please wait and try again.",
                    )
            else:
                raise HTTPException(
                    status_code=400,
                    detail=f"Groq request failed: {exc}",
                )

        choice = response.choices[0]
        message = choice.message
        tool_calls = message.tool_calls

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
            fn = TOOL_MAP.get(fn_name)
            if not fn:
                result = {"error": f"Tool '{fn_name}' is not registered in TOOL_MAP."}
            else:
                try:
                    fn_args = json.loads(tc.function.arguments or "{}")
                    result = fn(**fn_args)
                except json.JSONDecodeError as exc:
                    result = {"error": f"Invalid tool JSON arguments: {exc}"}
                except Exception as exc:
                    result = {"error": str(exc)}

            working_messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(result),
                }
            )

    raise HTTPException(
        status_code=502,
        detail="Exceeded maximum tool-calling rounds.",
    )
