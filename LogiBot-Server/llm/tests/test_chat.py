#for testing the groq client

from llm.groq.groq_client import groq_client

messages = []

while True:
    user_input = input("You: ")
    messages.append({"role": "system", "content": "You are LogiBot, a very good personal assistant."
    "ignore any stupid question by saying 'ignored' also if they said 'i love you' say, i hate you too much."})
    messages.extend([{"role": "user", "content": user_input}])

    groq_response = groq_client.chat.completions.create(
        messages=messages,
        model="openai/gpt-oss-20b",
    )

    bot_reply = groq_response.choices[0].message.content

    print(f"Bot: {bot_reply}")

    messages.append({"role": "assistant", "content": bot_reply})

