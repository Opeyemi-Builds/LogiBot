import json
from datetime import datetime
from pathlib import Path
from fastapi import HTTPException
from schemas.chatSchema import ChatBody, ChatResponse
from schemas.speech import InputText
from llm.groq.groq_client import groq_client
from assistant.prompt import SYSTEM_PROMPT
from db.messages import save_message, get_recent_messages
from tools.definitions import TOOLS
from tools.time_tools import get_current_time


def handle_chat(request: ChatBody) -> ChatResponse:

    conversation_id = "Logibot-Main"
    history = get_recent_messages(conversation_id)
    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]
    messages.extend(history)
    messages.append({
        "role": "user",
        "content": request.user_message
    })

    
    for _ in range(5):

        groq_response = groq_client.chat.completions.create(
            messages=messages,
            tools=TOOLS,
            model="openai/gpt-oss-20b"
        )

        message = groq_response.choices[0].message

        # No tool requested, final response received
        if not message.tool_calls:
            bot_reply = message.content

            if not bot_reply:
                raise HTTPException(
                    status_code=502,
                    detail="The model returned no reply."
                )

            break

        # Add the assistant's tool request
        messages.append({
            "role": "assistant",
            "content": message.content,
            "tool_calls": [
                call.model_dump(exclude_none=True)
                for call in message.tool_calls
            ]
        })

        # 6. Execute requested tools
        for tool_call in message.tool_calls:

            function_name = tool_call.function.name

            if function_name == "get_current_time":

                arguments = json.loads(
                    tool_call.function.arguments
                )

                if arguments != {}:
                    raise HTTPException(
                        status_code=502,
                        detail="Unexpected arguments for time tool."
                    )

                result = get_current_time()

            else:
                result = "Unknown tool."

            # 7. Send tool result back to Groq
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": str(result)
            })

    else:
        raise HTTPException(
            status_code=502,
            detail="Tool call limit reached."
        )

    # 8. Save completed conversation to Supabase
    save_message(
        conversation_id,
        "user",
        request.user_message
    )

    save_message(
        conversation_id,
        "assistant",
        bot_reply
    )

    # 9. Prepare updated history
    updated_history = [
        *history,
        {
            "role": "user",
            "content": request.user_message
        },
        {
            "role": "assistant",
            "content": bot_reply
        }
    ]

    # 10. Return response
    return ChatResponse(
        bot_reply=bot_reply,
        chat_history=updated_history
    )


# Audio directory
SERVER_DIR = Path(__file__).resolve().parent.parent
AUDIO_DIR = SERVER_DIR / "generated_audio"

AUDIO_DIR.mkdir(parents=True, exist_ok=True)


def handle_tts(request: InputText) -> dict:

    date_now = datetime.now().strftime(
        "%Y-%m-%d_%H-%M-%S_%f"
    )

    speech_file_path = AUDIO_DIR / f"{date_now}.wav"

    try:
        response = groq_client.audio.speech.create(
            model="canopylabs/orpheus-v1-english",
            input=request.message,
            voice="troy",
            response_format="wav"
        )

        response.write_to_file(str(speech_file_path))

        return {
            "message": "Text-to-speech conversion successful",
            "file_path": str(speech_file_path)
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Text-to-speech conversion failed."
        )