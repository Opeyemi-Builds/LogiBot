from groq_client import groq_client

speech_file_path = "LogiBot-Server/generated audio" 
model = "canopylabs/orpheus-v1-english"
voice = "troy"
text = "Hi my name is Opeyemi how are you doing? suiiiiiii"
response_format = "wav"

response = groq_client.audio.speech.create(
    model=model,
    voice=voice,
    input=text,
    response_format=response_format
)
def tts(text: str, speech_file_path: str = "orpheus-english.wav", model: str = "canopylabs/orpheus-v1-english", voice: str = "troy", response_format: str = "wav"):
    response = groq_client.audio.speech.create(
        model=model,
        voice=voice,
        input=text,
        response_format=response_format
    )
response.write_to_file(speech_file_path)
