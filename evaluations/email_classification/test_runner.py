from pathlib import Path
import asyncio
from .test_func import load_dataset, test_email_classification, load_outputs
from app.features.email_classification import load_prompt
from api.config import get_llm

GOLDEN = Path(__file__).resolve().parents[2] / "datasets" / "email_classification" / "emails.json"

def main():
    llm = get_llm()
    # Reuse one event loop for the shared async client. DeepEval's synchronous
    # evaluate() runs between batches, outside an already-running event loop.
    with asyncio.Runner() as runner:
        try:
            version, dataset = load_dataset(GOLDEN)
            prompts_dir = Path(__file__).resolve().parents[2] / "app" / "prompts" / "email_classification"
            prompts_paths = [prompts_dir / "first.yml", prompts_dir / "second.yml"]

            for prompt_path in prompts_paths:
                prompt_name, prompt = load_prompt(prompt_path)
                outputs, usage = runner.run(load_outputs(dataset=dataset, prompt=prompt))
                result = test_email_classification(outputs=outputs, dataset=dataset, version=version, prompt_name=prompt_name, usage=usage)
                print(result)
        finally:
            runner.run(llm.aclose())


if __name__ == "__main__":
    main()
