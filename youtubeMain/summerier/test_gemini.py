from operator import imod
import time
from google import genai
from google.genai import types
import os
from dotenv import load_dotenv

load_dotenv()

client=genai.Client(api_key=os.getenv('API_KEY'))

start=time.perf_counter()

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents="Reply with exactly one word: OK",
    config=types.GenerateContentConfig(
        thinking_config=types.ThinkingConfig(
            thinking_level="MINIMAL"
        ),
        max_output_tokens=8
    )
)

elapsed = time.perf_counter() - start

print("Response:", response.text)
print("Generation time:", round(elapsed, 2), "seconds")


