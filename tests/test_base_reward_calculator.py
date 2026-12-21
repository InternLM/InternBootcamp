import importlib.util
from pathlib import Path

import pytest

# Load the module by path: `import internbootcamp` imports every bootcamp.
_path = Path(__file__).resolve().parents[1] / "internbootcamp" / "src" / "base_reward_calculator.py"
_spec = importlib.util.spec_from_file_location("base_reward_calculator", _path)
brc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(brc)


class Calc(brc.BaseRewardCalculator):
    """Verifier accepts the answer "42"."""

    @staticmethod
    def extract_output(output_str):
        return output_str.rsplit("</think>", 1)[-1].strip() or None

    @classmethod
    def _verify_correction(cls, extract_solution, identity, **kwargs):
        return extract_solution == "42"


class DownCalc(Calc):
    @classmethod
    def _verify_correction(cls, extract_solution, identity, **kwargs):
        raise ConnectionError("verifier service is down")


OUTPUT = "<think>short</think>42"


def test_correct_without_penalty():
    assert Calc.verify_score(OUTPUT, {}) == 1.0


def test_short_penalty_with_default_think_threshold_does_not_crash():
    # think_threshold=0 is the default everywhere; it used to raise ZeroDivisionError
    score = Calc.verify_score(OUTPUT, {}, short_penalty=True, think_threshold=0)
    assert score == pytest.approx(min(len(OUTPUT) / 256, len("42") / 256))


def test_short_penalty_with_all_thresholds_set_is_unchanged():
    score = Calc.verify_score(OUTPUT, {}, short_penalty=True, short_threshold=256, think_threshold=100, ans_threshold=256)
    assert score == pytest.approx(min(len(OUTPUT) / 256, 2 / 256, len("<think>short</think>") / 100))


def test_long_enough_output_is_not_penalised_with_zero_think_threshold():
    output = "<think>" + "x" * 300 + "</think>" + "42" + " " * 300
    assert Calc.verify_score(output, {}, short_penalty=True, think_threshold=0) == 1.0


def test_verifier_error_still_returns_zero_by_default():
    assert DownCalc.verify_score(OUTPUT, {}) == 0.0


def test_verifier_error_can_be_told_apart_from_a_wrong_answer():
    with pytest.raises(brc.VerificationError):
        DownCalc.verify_score(OUTPUT, {}, raise_on_verifier_error=True)
    # a wrong answer is still just 0.0, and a malformed output (nothing extracted) too
    assert Calc.verify_score("<think>t</think>41", {}, raise_on_verifier_error=True) == 0.0
    assert Calc.verify_score("<think>t</think>", {}, raise_on_verifier_error=True) == 0.0
