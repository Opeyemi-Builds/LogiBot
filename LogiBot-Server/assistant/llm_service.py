# llmservice.py
from fastapi import HTTPException

from llm.groq.groq_client import groq_client
from tools.definitions import MODEL, TOOLS


def generate_reply(messages: list[dict]) -> str:
    response = groq_client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=1,
        max_completion_tokens=2048,
        top_p=1,
        stream=False,
        stop=None,
        tool_choice="auto",
        tools=TOOLS,
    )

    content = response.choices[0].message.content
    if not content:
        raise HTTPException(
            status_code=502,
            detail="The model returned an empty response.",
        )

    return content
