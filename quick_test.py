from parser import parse_formula, formula_to_string
from baseline import prove_baseline
from improved import prove_improved


tests = [
    "(exists x. P(x)) -> forall x. P(x)",
    "(forall x. (P(x) -> Q(x))) -> (P(a) -> Q(a))",
    "exists x. P(x) -> forall x. P(x)",
    "forall x. (P(x) -> Q(x)) -> (P(a) -> Q(a))"
]

for i, text in enumerate(tests, start=1):
    formula = parse_formula(text)

    print("=" * 60)
    print(f"Test {i}")
    print("Input: ", text)
    print("Parsed:", formula_to_string(formula))

    b_result, b_steps, b_time = prove_baseline(formula, timeout_seconds=5)
    i_result, i_steps, i_time = prove_improved(formula, timeout_seconds=5)

    print("Baseline:", b_result, "| steps:", b_steps, "| time:", f"{b_time:.4f}s")
    print("Improved:", i_result, "| steps:", i_steps, "| time:", f"{i_time:.4f}s")