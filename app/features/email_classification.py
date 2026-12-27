from openai.types.responses import Response, ResponseUsage
from api.config import LLM, get_llm
import json
import yaml

def load_prompt(yaml_file: str):
    with open(yaml_file, "r", encoding="utf-8") as file:
        data : dict = yaml.safe_load(file)

    system_prompt = data["systemPrompt"]
    examples = data.get("examples") or ""
    if isinstance(examples, list):
        examples = "\n".join(examples)
    prompt = system_prompt + (f"\nExamples:\n{examples}" if examples else "")
    name = data["name"]

    return name, prompt

def classify(email: str | list[str], prompt: str) -> tuple[dict, ResponseUsage | None] | list[tuple[dict, ResponseUsage | None]]:
    if isinstance(email, list):
        return [classify(item, prompt) for item in email]

    llm = get_llm()
    input = f"{prompt} \\n here is the email: {email}"
    response : Response = llm.client.responses.create(
        model=llm.model,
        input=input,
        text={"format": {"type": "json_object"}},
    )

    output = json.loads(response.output_text)
    output["input"] = input
    output["model_name"] = llm.model
    usage = response.usage

    return output, usage


async def classify_async(email: str, prompt: str, llm: LLM | None = None) -> tuple[dict, ResponseUsage | None]:
    llm = llm if llm is not None else get_llm()
    input = f"{prompt} \\n here is the email: {email}"
    response = await llm.async_client.responses.create(
        model=llm.model,
        input=input,
        text={"format": {"type": "json_object"}},
    )
    output = json.loads(response.output_text)
    output["input"] = input
    output["model_name"] = llm.model
    return output, response.usage

