
# config.py
import os
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseModel):
    app_name: str = Field(default=os.getenv("APP_NAME", "Interview Bot"))
    model_name: str = Field(default=os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")

    temperature: float = float(os.getenv("TEMPERATURE", 0.2))
    max_tokens: int = int(os.getenv("MAX_TOKENS", 512))

    use_question_bank: bool = os.getenv("USE_QUESTION_BANK", "true").lower() == "true"

settings = Settings()
