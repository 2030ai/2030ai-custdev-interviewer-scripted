#!/usr/bin/env python3
"""Print a CustDev assignment for an agent. No model calls."""

import argparse
from itertools import count
from pathlib import Path


# Keep programmatic output names available without a second set of instructions.
STEPS = (
    ("Startup Structurer", "1 startup mix.md", "1-startup-mix.md"),
    ("Question Generator", "2 questions.md", "2-questions.md"),
    ("Persona Creator", "3 person.md", "3-person-{:02d}.md"),
    ("Interview Simulator", "4 script.md", "4-script-{:02d}.md"),
    ("Interview Analyzer", "5 analyse.md", "5-analyse.md"),
    ("Reels Scriptwriter", "6 reels.md", "6-reels.md"),
)


class SimpleCustDevOrchestrator:
    def __init__(self, prompts_dir: str = "prompts", outputs_dir: str = "outputs"):
        self.prompts_dir = Path(prompts_dir)
        self.outputs_dir = Path(outputs_dir)
        self.project_path = None

    def create_project_directory(self, idea: str) -> Path:
        name = idea.lower().replace(" ", "-")[:50]
        slug = "".join(c for c in name if c.isalnum() or c == "-").strip("-") or "idea"
        for number in count(1):
            path = self.outputs_dir / (slug if number == 1 else f"{slug}-{number}")
            try:
                path.mkdir(parents=True)
            except FileExistsError:
                continue
            return path

    def read_prompt(self, prompt_file: str) -> str:
        return (self.prompts_dir / prompt_file).read_text(encoding="utf-8")

    def read_file(self, filename: str) -> str:
        return (self.project_path / filename).read_text(encoding="utf-8")

    def get_step_info(self, step: int, idea: str = "") -> dict:
        if not 1 <= step <= len(STEPS):
            return {}
        name, prompt_file, output_file = STEPS[step - 1]
        prompt = self.read_prompt(prompt_file)
        # The heading names the step and the opening paragraph describes its inputs.
        heading, _, body = prompt.partition("\n")
        context = f"Идея — {idea}" if step == 1 else body.strip().partition("\n\n")[0]
        info = {
            "name": name,
            "prompt_file": prompt_file,
            "output_file": output_file,
            "description": heading.lstrip("# "),
            "input_context": context,
            "prompt": prompt,
        }
        if step in (3, 4):
            info["count"] = 10
        return info

    def print_step_instruction(self, step: int, idea: str = ""):
        """Print one self-contained prompt, including its inputs and output names."""
        info = self.get_step_info(step, idea)
        if not info:
            raise ValueError(f"Нет шага {step}")
        if idea:
            print(f"Идея — {idea}")
        if self.project_path:
            print(f"Папка прогона — {self.project_path}")
        print(info["prompt"])

    def run_interactive(self, idea: str) -> Path:
        """Prepare all instructions before reserving a new output directory."""
        prompts = [self.read_prompt(filename) for _, filename, _ in STEPS]
        self.project_path = self.create_project_directory(idea)
        print(f"Выполни задание по AGENTS.md для идеи «{idea}».")
        print(f"Папка прогона уже создана — {self.project_path}. Используй её.\n")
        print("\n".join(prompts))
        return self.project_path


def main():
    parser = argparse.ArgumentParser(description="Подготовить задание для агента CustDev")
    parser.add_argument("idea", help="Описание идеи")
    args = parser.parse_args()
    if not args.idea.strip():
        parser.error("Укажите идею")
    try:
        SimpleCustDevOrchestrator().run_interactive(args.idea)
    except OSError as error:
        parser.exit(1, f"Не удалось подготовить задание — {error}\n")


if __name__ == "__main__":
    main()
