from baseline import (
    Branch, key_formula, key_term,
    substitute_formula, collect_terms,
    is_closed, fresh_constant
)
from parser import (
    And, Or, Implies, Iff, Not, ForAll, Exists,
    parse_file, formula_to_string
)
import time


def prove_improved(formula, timeout_seconds=5, max_steps=10000, max_fresh_constants=2):
    start = time.time()
    branches = [Branch(left=[], right=[formula])]
    steps = 0
    fresh_counter = 0

    while branches:
        if time.time() - start > timeout_seconds:
            return "timeout", steps, time.time() - start

        if steps > max_steps:
            return "timeout", steps, time.time() - start

        branch = branches.pop()
        steps += 1

        if is_closed(branch):
            continue

        changed = False

        # ---------- Non-branching LEFT rules ----------
        for f in list(branch.left):
            if isinstance(f, And):
                branch.left.remove(f)
                branch.left.extend([f.left, f.right])
                branches.append(branch)
                changed = True
                break

            if isinstance(f, Not):
                branch.left.remove(f)
                branch.right.append(f.formula)
                branches.append(branch)
                changed = True
                break

            if isinstance(f, Exists):
                branch.left.remove(f)
                c = fresh_constant(fresh_counter)
                fresh_counter += 1
                branch.left.append(substitute_formula(f.body, f.var, c))
                branches.append(branch)
                changed = True
                break

        if changed:
            continue

        # ---------- Non-branching RIGHT rules ----------
        for f in list(branch.right):
            if isinstance(f, Or):
                branch.right.remove(f)
                branch.right.extend([f.left, f.right])
                branches.append(branch)
                changed = True
                break

            if isinstance(f, Implies):
                branch.right.remove(f)
                branch.left.append(f.left)
                branch.right.append(f.right)
                branches.append(branch)
                changed = True
                break

            if isinstance(f, Not):
                branch.right.remove(f)
                branch.left.append(f.formula)
                branches.append(branch)
                changed = True
                break

            if isinstance(f, ForAll):
                branch.right.remove(f)
                c = fresh_constant(fresh_counter)
                fresh_counter += 1
                branch.right.append(substitute_formula(f.body, f.var, c))
                branches.append(branch)
                changed = True
                break

        if changed:
            continue

        # ---------- Branching LEFT rules ----------
        for f in list(branch.left):
            if isinstance(f, Or):
                left_without = [x for x in branch.left if x is not f]

                branches.append(Branch(left_without + [f.left], list(branch.right), set(branch.used_instantiations)))
                branches.append(Branch(left_without + [f.right], list(branch.right), set(branch.used_instantiations)))

                changed = True
                break

            if isinstance(f, Implies):
                left_without = [x for x in branch.left if x is not f]

                branches.append(Branch(list(left_without), list(branch.right) + [f.left], set(branch.used_instantiations)))
                branches.append(Branch(list(left_without) + [f.right], list(branch.right), set(branch.used_instantiations)))

                changed = True
                break

            #  IFF on LEFT
            if isinstance(f, Iff):
                branch.left.remove(f)
                branch.left.append(Implies(f.left, f.right))
                branch.left.append(Implies(f.right, f.left))
                branches.append(branch)
                changed = True
                break

        if changed:
            continue

        # ---------- Branching RIGHT rules ----------
        for f in list(branch.right):
            if isinstance(f, And):
                right_without = [x for x in branch.right if x is not f]

                branches.append(Branch(list(branch.left), right_without + [f.left], set(branch.used_instantiations)))
                branches.append(Branch(list(branch.left), right_without + [f.right], set(branch.used_instantiations)))

                changed = True
                break

            #  IFF on RIGHT
            if isinstance(f, Iff):
                right_without = [x for x in branch.right if x is not f]

                branches.append(Branch(list(branch.left), right_without + [Implies(f.left, f.right)], set(branch.used_instantiations)))
                branches.append(Branch(list(branch.left), right_without + [Implies(f.right, f.left)], set(branch.used_instantiations)))

                changed = True
                break

        if changed:
            continue

        # ---------- Improved quantifier handling ----------
        terms = collect_terms(branch)

        for f in list(branch.left):
            if isinstance(f, ForAll):
                for t in terms:
                    inst_key = ("L", key_formula(f), key_term(t))

                    if inst_key not in branch.used_instantiations:
                        branch.used_instantiations.add(inst_key)
                        branch.left.append(substitute_formula(f.body, f.var, t))
                        branches.append(branch)
                        changed = True
                        break

                if changed:
                    break

                if fresh_counter < max_fresh_constants:
                    c = fresh_constant(fresh_counter)
                    fresh_counter += 1
                    branch.used_instantiations.add(("L", key_formula(f), key_term(c)))
                    branch.left.append(substitute_formula(f.body, f.var, c))
                    branches.append(branch)
                    changed = True

                break

        if changed:
            continue

        for f in list(branch.right):
            if isinstance(f, Exists):
                for t in terms:
                    inst_key = ("R", key_formula(f), key_term(t))

                    if inst_key not in branch.used_instantiations:
                        branch.used_instantiations.add(inst_key)
                        branch.right.append(substitute_formula(f.body, f.var, t))
                        branches.append(branch)
                        changed = True
                        break

                if changed:
                    break

                if fresh_counter < max_fresh_constants:
                    c = fresh_constant(fresh_counter)
                    fresh_counter += 1
                    branch.used_instantiations.add(("R", key_formula(f), key_term(c)))
                    branch.right.append(substitute_formula(f.body, f.var, c))
                    branches.append(branch)
                    changed = True

                break

        if changed:
            continue

        return "not_proved", steps, time.time() - start

    return "proved", steps, time.time() - start

if __name__ == "__main__":
    formulas = parse_file("easy.txt")

    print("Improved results:")
    print("-----------------")

    for i, formula in enumerate(formulas, start=1):
        result, steps, runtime = prove_improved(
            formula,
            timeout_seconds=5,
            max_fresh_constants=2
        )

        print(f"{i}. {formula_to_string(formula)}")
        print(f"   Result: {result}")
        print(f"   Steps: {steps}")
        print(f"   Time: {runtime:.4f}s")