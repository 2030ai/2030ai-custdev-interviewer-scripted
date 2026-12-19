"""Offline checks for the prompt handoff. No model or project outputs required."""

import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from simple_orchestrator import SimpleCustDevOrchestrator


PROMPTS = Path(__file__).resolve().parents[1] / "prompts"


class OrchestratorTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.outputs = Path(directory.name) / "outputs"
        self.agent = SimpleCustDevOrchestrator(PROMPTS, self.outputs)

    def test_full_assignment_uses_all_six_prompts_in_order(self):
        idea = "Поиск решений"
        with redirect_stdout(io.StringIO()) as out:
            path = self.agent.run_interactive(idea)

        instructions = out.getvalue()
        self.assertIn(idea, instructions)
        self.assertIn(str(path), instructions)
        self.assertEqual(list(path.iterdir()), [])
        prompts = sorted(PROMPTS.glob("[1-6] *.md"))
        self.assertEqual(len(prompts), 6)
        for prompt in prompts:
            _, found, instructions = instructions.partition(prompt.read_text(encoding="utf-8"))
            self.assertTrue(found, prompt.name)

    def test_single_step_uses_the_same_analysis_prompt(self):
        with redirect_stdout(io.StringIO()) as out:
            self.agent.print_step_instruction(5)
        prompt = (PROMPTS / "5 analyse.md").read_text(encoding="utf-8")
        self.assertEqual(out.getvalue().strip(), prompt.strip())

    def test_output_names_match_the_assignment(self):
        names = []
        for step in range(1, 7):
            info = self.agent.get_step_info(step)
            for i in range(1, info.get("count", 1) + 1):
                names.append(info["output_file"].format(i))
        self.assertEqual(len(set(names)), 24)
        self.assertEqual(names[2:12], [f"3-person-{n:02d}.md" for n in range(1, 11)])
        self.assertEqual(names[12:22], [f"4-script-{n:02d}.md" for n in range(1, 11)])
        self.assertEqual(names[-2:], ["5-analyse.md", "6-reels.md"])

    def test_repeat_run_keeps_old_report_separate(self):
        with redirect_stdout(io.StringIO()):
            first = self.agent.run_interactive("Поиск решений")
            report = first / "5-analyse.md"
            report.write_text("старый отчёт", encoding="utf-8")
            second = self.agent.run_interactive("Поиск решений")
        self.assertNotEqual(first, second)
        self.assertEqual(list(second.iterdir()), [])
        self.assertEqual(report.read_text(encoding="utf-8"), "старый отчёт")

    def test_missing_prompts_do_not_leave_a_partial_assignment(self):
        agent = SimpleCustDevOrchestrator(self.outputs / "missing", self.outputs)
        with redirect_stdout(io.StringIO()) as out, self.assertRaises(FileNotFoundError):
            agent.run_interactive("Поиск решений")
        self.assertEqual(out.getvalue(), "")
        self.assertFalse(self.outputs.exists())
