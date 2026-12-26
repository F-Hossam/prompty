from pathlib import Path
import asyncio
from .test_func import load_dataset, test_email_classification, load_outputs
from app.features.email_classification import load_prompt

GOLDEN = Path(__file__).resolve().parents[2] / "datasets" / "email_classification" / "emails.json"

version, dataset = load_dataset(GOLDEN)
prompts_dir = Path(__file__).resolve().parents[2] / "app" / "prompts"
prompts_paths = [prompts_dir / "first.yml", prompts_dir / "second.yml"]

for prompt_path in prompts_paths:
    prompt_name, prompt = load_prompt(prompt_path)
    outputs, usage = asyncio.run(load_outputs(dataset=dataset, prompt=prompt))
    result = test_email_classification(outputs=outputs, dataset=dataset, version=version, prompt_name=prompt_name, usage=usage)
    print(result)
