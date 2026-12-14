"""Compare local Ollama models on writing short video scripts (same prompt the engine uses).

Usage: .venv\\Scripts\\python.exe engine_ext\\compare_script_models.py model1 [model2 ...]
Prints each script with word count and seconds taken, so a human can fact-check them.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import config  # noqa: E402
from app.services import llm  # noqa: E402

TOPICS = [
    "why the Burj Khalifa is so tall",
    "3 surprising facts about camels",
    "how the Dubai Metro works",
]


def main():
    models = sys.argv[1:]
    if not models:
        sys.exit("Usage: compare_script_models.py model1 [model2 ...]")
    prompt = config.ui.get("video_script_prompt", "")
    for model in models:
        config.app["ollama_model_name"] = model
        print(f"\n######## {model}")
        for topic in TOPICS:
            t0 = time.time()
            script = llm.generate_script(video_subject=topic, language="en", video_script_prompt=prompt)
            took = time.time() - t0
            print(f"\n--- {topic}  [{len(script.split())} words, {took:.0f}s]\n{script}")


if __name__ == "__main__":
    main()
