from pathlib import Path
from .test_func import load_dataset, test_email_classification
from app.features.email_classification import load_prompt

GOLDEN = Path(__file__).resolve().parents[2] / "datasets" / "email_classification" / "emails.json"

version, dataset = load_dataset(GOLDEN)
prompts_dir = Path(__file__).resolve().parents[2] / "app" / "prompts"
prompts_paths = [prompts_dir / "first.yml", prompts_dir / "second.yml"]

for prompt_path in prompts_paths:
    prompt_name, prompt = load_prompt(prompt_path)
    result = test_email_classification(dataset=dataset,version=version, prompt=prompt, prompt_name=prompt_name)
    print(result)
