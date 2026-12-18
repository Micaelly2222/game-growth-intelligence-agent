"""Mede a segunda leitura sozinha, em pares rotulados de afirmação e frase citada."""

import argparse

from evals.common import read_json, write_json
from game_growth.agent import Trace, unsupported
from game_growth.llm import build_llm
from game_growth.report import Finding


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", default="ollama")
    parser.add_argument("--model")
    args = parser.parse_args()

    llm = build_llm(args.provider, args.model)
    counts = {"good_kept": 0, "good_removed": 0, "bad_kept": 0, "bad_removed": 0}
    mistakes = []
    for case in read_json("judge_cases.json"):
        item = Finding(claim=case["statement"], quote=case["quote"], source_id="")
        removed = unsupported(llm, item, Trace(model=llm.name)) is not None
        counts[f"{'good' if case['supported'] else 'bad'}_{'removed' if removed else 'kept'}"] += 1
        if removed == case["supported"]:
            mistakes.append(case["statement"])
    result = {"model": llm.name, "pairs": sum(counts.values()), **counts, "mistakes": mistakes}
    write_json("results_judge.json", result)
    print(result)


if __name__ == "__main__":
    main()
