from agents import AsyncOpenAI, OpenAIChatCompletionsModel, set_tracing_disabled
from dotenv import load_dotenv
import os

# Tracing off (hum logs/telemetry nahi bhej rahe)
set_tracing_disabled(True)

# Load env
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    print("⚠️  OPENAI_API_KEY missing in .env")

# OpenAI model (cost‑friendly; need be you can switch to 'gpt-4o')
openai_client = AsyncOpenAI(api_key=OPENAI_API_KEY)
model = OpenAIChatCompletionsModel(model="gpt-4o-mini", openai_client=openai_client)
