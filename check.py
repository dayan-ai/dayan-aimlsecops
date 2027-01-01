"""Recompute primary coverage from raw synthetic events without a fitted model."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import sys

root = Path(__file__).resolve().parent
src = root / "benchmark"
sys.path.insert(0, str(src))
import simulation
from review import review
from scoring import score


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to enable verification")
    for filename, digest in json.loads((src / "lock.json").read_text())["code"].items():
        assert hashlib.sha256((src / filename).read_bytes()).hexdigest() == digest, filename
    counts = Counter()
    for seed in range(270141, 270201):
        cases, rows, oracle, _ = simulation.generate(seed)
        aliases, reverse = simulation.tokenize(rows, seed, True)
        mask = dict(simulation.masks(rows, seed))["random10"]
        # No cap truncation at the full budget. The reviewer only sees surviving rows.
        evidence = [row for i, row in enumerate(aliases) if i not in mask]
        verdicts = review(evidence, "M1")
        result = score(oracle, reverse, evidence, verdicts)
        counts["cases"] += len(cases)
        counts["n"] += len(oracle)
        counts["supported"] += result["supported"]
        counts["unknown"] += sum(v["decision"] == "unknown" for v in verdicts.values())
        counts["unseen"] += len(oracle) - len(verdicts)
    assert counts == dict(cases=19200, n=21600, supported=12251, unknown=7290, unseen=2059), counts
    print(dict(counts))
    print(f"Supported coverage {counts['supported']/counts['n']:.2%}")


if __name__ == "__main__":
    main()
