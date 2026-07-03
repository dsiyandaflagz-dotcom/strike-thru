from __future__ import annotations

import argparse

from src.evo_dev.evolutionary_executive import run_evolutionary_executive


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--generations", type=int, default=1)
    parser.add_argument("--population-size", type=int, default=3)
    parser.add_argument("--optimizer", default="evo_dev_delayed_bo")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    print(run_evolutionary_executive(generations=args.generations, population_size=args.population_size, optimizer=args.optimizer, dry_run=args.dry_run))


if __name__ == "__main__":
    main()

