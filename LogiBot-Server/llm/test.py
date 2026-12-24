from groq_client import groq_client

messages = []

while True:
    user_input = input("You: ")

    messages.append({"role": "user", "content": user_input})

    groq_response = groq_client.chat.completions.create(
        messages=messages,
        model="openai/gpt-oss-20b",
    )

    bot_reply = groq_response.choices[0].message.content

    print(f"Bot: {bot_reply}")

    messages.append({"role": "assistant", "content": bot_reply})

