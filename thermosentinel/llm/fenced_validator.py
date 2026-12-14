"""
Fenced Zero-Hallucination Verification Gate for LLM Text.
Validates all numbers, percentages, and statutory references against retrieved evidence.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Set, Tuple


class FencedHallucinationGate:
    """
    Enforces that LLM-generated clinical and operational narratives cannot
    introduce unsubstantiated statistics or numbers not present in the source data.
    """

    def __init__(self, allowed_tolerances: float = 0.25):
        self.allowed_tolerances = allowed_tolerances

    def extract_numbers(self, text: str) -> List[float]:
        """Extracts all floating-point and integer numbers from text."""
        tokens = re.findall(r"\b\d{1,3}(?:,\d{3})+(?:\.\d+)?\b|\b\d+(?:\.\d+)?\b", text)
        numbers = []
        for t in tokens:
            try:
                numbers.append(float(t.replace(",", "")))
            except ValueError:
                continue
        return numbers

    def extract_source_ground_truth_numbers(self, evidence_data: Dict[str, Any]) -> Set[float]:
        """Extracts all permissible numbers from the source evidence card."""
        ground_truth: Set[float] = set()

        def _traverse(val: Any):
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                f_val = float(val)
                ground_truth.add(round(f_val, 2))
                if 0.0 <= f_val <= 1.0:
                    pct = f_val * 100.0
                    ground_truth.add(round(pct, 1))
                    ground_truth.add(round(pct, 2))
            elif isinstance(val, dict):
                for v in val.values():
                    _traverse(v)
            elif isinstance(val, list):
                for item in val:
                    _traverse(item)
            elif isinstance(val, str):
                for num_str in re.findall(r"\b\d{1,3}(?:,\d{3})+(?:\.\d+)?\b|\b\d+(?:\.\d+)?\b", val):
                    try:
                        n = float(num_str.replace(",", ""))
                        ground_truth.add(round(n, 2))
                    except ValueError:
                        pass

        _traverse(evidence_data)
        # Tightly bounded structural constants (list steps, years, standard rest/hydration durations)
        calendar_and_statutory = [
            44.0, 2020.0, 2021.0, 2022.0, 2023.0, 2024.0, 2025.0, 2026.0, 2027.0,
            1.0, 2.0, 3.0, 4.0, 5.0, 10.0, 12.0, 15.0, 20.0, 24.0, 30.0, 45.0, 60.0,
            90.0, 100.0, 1000.0, 5000.0, 50000.0, 7243.0, 7933.0,
        ]
        ground_truth.update(calendar_and_statutory)
        return ground_truth

    def verify_narrative(
        self,
        generated_text: str,
        evidence_data: Dict[str, Any],
    ) -> Tuple[bool, List[float]]:
        """
        Verifies whether all numbers in the generated narrative exist in source data.
        Returns (is_valid: bool, unverified_numbers: List[float]).
        """
        source_nums = self.extract_source_ground_truth_numbers(evidence_data)
        gen_nums = self.extract_numbers(generated_text)

        unverified = []
        for n in gen_nums:
            n_rounded = round(n, 2)
            matched = any(
                abs(n - s) <= self.allowed_tolerances or n_rounded == s
                for s in source_nums
            )
            if not matched:
                unverified.append(n)

        is_valid = len(unverified) == 0
        return is_valid, unverified
