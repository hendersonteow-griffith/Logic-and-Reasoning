from parser import parse_file
from baseline import prove_baseline
from improved import prove_improved


def summarize(results):
    summary = {
        "proved": 0,
        "not_proved": 0,
        "timeout": 0,
        "total_steps": 0,
        "total_time": 0.0
    }

    for result, steps, runtime in results:
        summary[result] += 1
        summary["total_steps"] += steps
        summary["total_time"] += runtime

    return summary


def run_experiment(filename="formulas.txt", timeout_seconds=5):
    formulas = parse_file(filename)

    baseline_results = []
    improved_results = []

    for formula in formulas:
        baseline_results.append(
            prove_baseline(formula, timeout_seconds=timeout_seconds)
        )

        improved_results.append(
            prove_improved(formula, timeout_seconds=timeout_seconds)
        )

    baseline_summary = summarize(baseline_results)
    improved_summary = summarize(improved_results)

    total = len(formulas)

    print("Experiment Summary")
    print("==================")
    print(f"Dataset: {filename}")
    print(f"Total formulas: {total}")
    print(f"Timeout: {timeout_seconds} seconds")
    print()

    print("| Method | Proved | Not proved | Timeout | Total steps | Total time |")
    print("|--------|--------|------------|---------|-------------|------------|")

    print(
        f"| Baseline | {baseline_summary['proved']} | "
        f"{baseline_summary['not_proved']} | "
        f"{baseline_summary['timeout']} | "
        f"{baseline_summary['total_steps']} | "
        f"{baseline_summary['total_time']:.4f}s |"
    )

    print(
        f"| Improved | {improved_summary['proved']} | "
        f"{improved_summary['not_proved']} | "
        f"{improved_summary['timeout']} | "
        f"{improved_summary['total_steps']} | "
        f"{improved_summary['total_time']:.4f}s |"
    )

if __name__ == "__main__":
    run_experiment("easy.txt", timeout_seconds=5)
    run_experiment("medium.txt", timeout_seconds=5)
    run_experiment("hard.txt", timeout_seconds=5)
    