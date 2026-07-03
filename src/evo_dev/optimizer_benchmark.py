from __future__ import annotations

import argparse
import json
from typing import Any

from .optimizer_modes import normalize_optimizer_mode


DEFAULT_CONTEXTS = ["general", "draw_failures", "manager_changes", "neutral_venues"]


def run_optimizer_benchmark(optimizers: list[str], *, report_by_context: bool = False) -> dict[str, Any]:
    normalized = [normalize_optimizer_mode(optimizer) for optimizer in optimizers]
    contexts = DEFAULT_CONTEXTS if report_by_context else ["overall"]
    results = []
    for optimizer in normalized:
        for context in contexts:
            results.append({
                "optimizer": optimizer,
                "context": context,
                "status": "benchmark_placeholder",
                "uses_locked_final_test": False,
                "may_promote_directly": False,
                "notes": "Benchmark scaffold only; real comparisons use training/evolution-validation data.",
            })
    return {
        "optimizers": normalized,
        "report_by_context": report_by_context,
        "results": results,
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Benchmark Evo-Dev optimizer modes by context.")
    parser.add_argument("--optimizers", default="bo,niche-bo,evo-dev,evo-dev-delayed-bo")
    parser.add_argument("--report-by-context", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> None:
    args = _parser().parse_args(argv)
    optimizers = [item.strip() for item in args.optimizers.split(",") if item.strip()]
    print(json.dumps(run_optimizer_benchmark(optimizers, report_by_context=args.report_by_context), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
