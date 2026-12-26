import json
import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

groq_client = Groq(
    api_key=os.getenv("GROQ_API_KEY"),
)

MODEL = "openai/gpt-oss-20b"
TOOLS = [
    {"type":"browser_search"},
    {"type":"code_interpreter"}
]

payload = {
    "model": MODEL,
    "messages": [
        {"role": "user", "content": "Search the web for the latest Groq built-in browser_search docs."}
    ],
    "tools": TOOLS,
}

print("OUTBOUND PAYLOAD")
print(json.dumps(payload, indent=2))

response = groq_client.chat.completions.create(**payload)

print("\n=== RAW RESPONSE ===")
print(json.dumps(response.model_dump(), indent=2, default=str))
