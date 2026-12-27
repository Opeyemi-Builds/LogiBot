import json
import logging
from typing import Any
from fastapi import HTTPException
from groq import BadRequestError, RateLimitError
from llm.groq.groq_client import groq_client
from tools.definitions import MODEL, TOOLS, TOOL_MAP

logger = logging.getLogger(__name__)

# Fallback list containing only custom function tools (excludes built-ins like browser_search).
LOCAL_TOOLS = [t for t in TOOLS if t.get("type") == "function"]


def _call_groq(messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None, temperature: float = 0.7):

    kwargs: dict[str, Any] = {
        "model": MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_completion_tokens": 4096,
        "top_p": 1,
        "stream": False,
    }
    if tools:
        kwargs["tools"] = tools
        kwargs["tool_choice"] = "auto"

    return groq_client.chat.completions.create(**kwargs)


def _execute_tool(name: str, raw_arguments: str | None) -> dict[str, Any]:
    """Safely parse arguments and run a registered local tool."""
    fn = TOOL_MAP.get(name)
    if not fn:
        return {"error": f"Tool '{name}' is not registered in TOOL_MAP."}

    try:
        args = json.loads(raw_arguments or "{}")
        return fn(**args)
    except json.JSONDecodeError as exc:
        logger.warning("Invalid JSON arguments for tool %s: %s", name, exc)
        return {"error": f"Invalid tool JSON arguments: {exc}"}
    except Exception as exc:
        logger.exception("Error executing tool %s", name)
        return {"error": str(exc)}


def generate_reply(messages: list[dict[str, Any]], max_rounds: int = 8) -> str:
    """Run the LLM conversation loop with automatic tool execution."""
    working_messages = list(messages)
    active_tools = TOOLS
    retry_nudged = False

    for round_idx in range(max_rounds):
        try:
            response = _call_groq(working_messages, active_tools)
        except RateLimitError as exc:
            logger.warning("Groq rate limit hit on round %d: %s", round_idx + 1, exc)
            raise HTTPException(
                status_code=429,
                detail="Groq rate limit reached. Please wait a moment and try again.",
            ) from exc
        except BadRequestError as exc:
            err_text = str(exc)

            if "not in request.tools" in err_text:
                # The model hallucinated a tool name Groq doesn't know about.
                # Nudge it with a system message and retry once.
                if not retry_nudged:
                    retry_nudged = True
                    logger.warning("Model called an unknown tool, retrying with nudge: %s", err_text)
                    working_messages.append(
                        {
                            "role": "system",
                            "content": (
                                "You called a tool that does not exist. Only call tools listed in your "
                                "available tools, using their exact names. If none fits, answer directly."
                            ),
                        }
                    )
                    try:
                        response = _call_groq(working_messages, active_tools)
                    except (BadRequestError, RateLimitError) as retry_exc:
                        logger.error("Groq retry after nudge failed: %s", retry_exc)
                        raise HTTPException(
                            status_code=400,
                            detail=f"Groq request failed: {retry_exc}",
                        ) from retry_exc
                else:
                    logger.error("Groq BadRequestError: %s", err_text)
                    raise HTTPException(
                        status_code=400,
                        detail=f"Groq request failed: {exc}",
                    ) from exc
            elif active_tools is TOOLS and "tool_use_failed" in err_text:
                logger.warning("Retrying with LOCAL_TOOLS after BadRequestError: %s", err_text)
                active_tools = LOCAL_TOOLS
                try:
                    response = _call_groq(working_messages, active_tools)
                except RateLimitError as retry_exc:
                    raise HTTPException(
                        status_code=429,
                        detail="Groq rate limit reached during fallback. Please wait and try again.",
                    ) from retry_exc
            else:
                logger.error("Groq BadRequestError: %s", err_text)
                raise HTTPException(
                    status_code=400,
                    detail=f"Groq request failed: {exc}",
                ) from exc

        message = response.choices[0].message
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
            result = _execute_tool(tc.function.name, tc.function.arguments)
            working_messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(result, default=str),
                }
            )

    raise HTTPException(
        status_code=502,
        detail="Exceeded maximum tool-calling rounds.",
    )
