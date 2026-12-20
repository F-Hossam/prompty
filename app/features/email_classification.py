from openai import OpenAI
from openai.types.responses import Response
import json
import os
from dotenv import load_dotenv
import yaml

load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")
model = os.getenv("DEFAULT_MODEL")
reasoning = os.getenv("DEFAULT_REASONING")

client = OpenAI(api_key=api_key)

def load_prompt(yaml_file: str):
    with open(yaml_file, "r", encoding="utf-8") as file:
        data : dict = yaml.safe_load(file)

    system_prompt = data["systemPrompt"]
    examples = data["examples"] if "examples" in data else []
    prompt = system_prompt + (f"examples: {" ".join(examples)}" if len(examples) > 0 else "")
    name = data["name"]

    return name, prompt

def classify(email: str | list[str], prompt: str) -> dict | list[dict]:
    if isinstance(email, list):
        return [classify(item, prompt) for item in email]

    input = f"{prompt} \\n here is the email: {email}"
    response : Response = client.responses.create(
        model=model,
        input=input,
        text={"format": {"type": "json_object"}},
    )

    output = json.loads(response.output_text)
    output["input"] = input

    return output

