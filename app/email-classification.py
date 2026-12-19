from openai import OpenAI
import os
from dotenv import load_dotenv
import yaml

load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")
model = os.getenv("DEFAULT_MODEL")
reasoning = os.getenv("DEFAULT_REASONING")

client = OpenAI()

def load_prompt(yaml_file: str):
    with open(yaml_file, "r", encoding="utf-8") as file:
        data = yaml.safe_load(file)
    return prompt

def classify(email: str, prompt: str) -> object:
    response = client.responses.create(
        api_key=api_key,
        model=model,
        prompt=prompt,
        reasoning=reasoning,
        input=email,
    )
    return response