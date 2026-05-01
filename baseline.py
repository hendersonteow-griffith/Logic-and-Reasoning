import time
from dataclasses import dataclass, field
from parser import (
    Var, Const, Func, Atom, Eq, NotEq, Not, And, Or, Implies, Iff,
    ForAll, Exists, parse_file, formula_to_string, term_to_string
)


@dataclass
class Branch:
    left: list
    right: list
    used_instantiations: set = field(default_factory=set)


def key_formula(f):
    return formula_to_string(f)


def key_term(t):
    return term_to_string(t)


def substitute_term(term, var_name, replacement):
    if isinstance(term, Var) and term.name == var_name:
        return replacement

    if isinstance(term, Func):
        return Func(term.name, [substitute_term(arg, var_name, replacement) for arg in term.args])

    return term


def substitute_formula(formula, var_name, replacement):
    if isinstance(formula, Eq):
        return Eq(
            substitute_term(formula.left, var_name, replacement),
            substitute_term(formula.right, var_name, replacement)
        )

    if isinstance(formula, NotEq):
        return NotEq(
            substitute_term(formula.left, var_name, replacement),
            substitute_term(formula.right, var_name, replacement)
        )

    if isinstance(formula, Atom):
        return Atom(formula.name, [substitute_term(arg, var_name, replacement) for arg in formula.args])

    if isinstance(formula, Not):
        return Not(substitute_formula(formula.formula, var_name, replacement))

    if isinstance(formula, And):
        return And(
            substitute_formula(formula.left, var_name, replacement),
            substitute_formula(formula.right, var_name, replacement)
        )

    if isinstance(formula, Or):
        return Or(
            substitute_formula(formula.left, var_name, replacement),
            substitute_formula(formula.right, var_name, replacement)
        )

    if isinstance(formula, Implies):
        return Implies(
            substitute_formula(formula.left, var_name, replacement),
            substitute_formula(formula.right, var_name, replacement)
        )

    if isinstance(formula, Iff):
        return Iff(
            substitute_formula(formula.left, var_name, replacement),
            substitute_formula(formula.right, var_name, replacement)
        )

    if isinstance(formula, ForAll):
        if formula.var == var_name:
            return formula
        return ForAll(formula.var, substitute_formula(formula.body, var_name, replacement))

    if isinstance(formula, Exists):
        if formula.var == var_name:
            return formula
        return Exists(formula.var, substitute_formula(formula.body, var_name, replacement))

    return formula

def collect_terms_from_term(term, result):
    if isinstance(term, Const):
        result.append(term)

    elif isinstance(term, Func):
        result.append(term)
        for arg in term.args:
            collect_terms_from_term(arg, result)


def collect_terms_from_formula(formula, result):
    if isinstance(formula, Atom):
        for arg in formula.args:
            collect_terms_from_term(arg, result)
    elif isinstance(formula, (Eq, NotEq)):
        collect_terms_from_term(formula.left, result)
        collect_terms_from_term(formula.right, result)

    elif isinstance(formula, Not):
        collect_terms_from_formula(formula.formula, result)

    elif isinstance(formula, (And, Or, Implies, Iff)):
        collect_terms_from_formula(formula.left, result)
        collect_terms_from_formula(formula.right, result)

    elif isinstance(formula, (ForAll, Exists)):
        collect_terms_from_formula(formula.body, result)


def collect_terms(branch):
    result = []

    for f in branch.left + branch.right:
        collect_terms_from_formula(f, result)

    unique = {}
    for t in result:
        unique[key_term(t)] = t

    if not unique:
        unique["a"] = Const("a")

    return list(unique.values())


def same_term(a, b):
    return term_to_string(a) == term_to_string(b)


def replace_term(term, old, new):
    if same_term(term, old):
        return new

    if isinstance(term, Func):
        return Func(term.name, [replace_term(arg, old, new) for arg in term.args])

    return term


def rewrite_formula(formula, old, new):
    if isinstance(formula, Atom):
        return Atom(formula.name, [replace_term(arg, old, new) for arg in formula.args])

    if isinstance(formula, Eq):
        return Eq(
            replace_term(formula.left, old, new),
            replace_term(formula.right, old, new)
        )

    if isinstance(formula, NotEq):
        return NotEq(
            replace_term(formula.left, old, new),
            replace_term(formula.right, old, new)
        )

    if isinstance(formula, Not):
        return Not(rewrite_formula(formula.formula, old, new))

    if isinstance(formula, And):
        return And(
            rewrite_formula(formula.left, old, new),
            rewrite_formula(formula.right, old, new)
        )

    if isinstance(formula, Or):
        return Or(
            rewrite_formula(formula.left, old, new),
            rewrite_formula(formula.right, old, new)
        )

    if isinstance(formula, Implies):
        return Implies(
            rewrite_formula(formula.left, old, new),
            rewrite_formula(formula.right, old, new)
        )

    if isinstance(formula, Iff):
        return Iff(
            rewrite_formula(formula.left, old, new),
            rewrite_formula(formula.right, old, new)
        )

    if isinstance(formula, ForAll):
        return ForAll(formula.var, rewrite_formula(formula.body, old, new))

    if isinstance(formula, Exists):
        return Exists(formula.var, rewrite_formula(formula.body, old, new))

    return formula


def apply_equality_rewrite(branch):
    equalities = [f for f in branch.left if isinstance(f, Eq)]

    for eq in equalities:
        old = eq.right
        new = eq.left

        branch.left = [rewrite_formula(f, old, new) for f in branch.left]
        branch.right = [rewrite_formula(f, old, new) for f in branch.right]

    return branch


def is_closed(branch):
    branch = apply_equality_rewrite(branch)

    left_set = {key_formula(f) for f in branch.left}
    right_set = {key_formula(f) for f in branch.right}

    # Standard closure
    if left_set.intersection(right_set):
        return True

    # Reflexivity: t = t is always true
    for f in branch.right:
        if isinstance(f, Eq) and same_term(f.left, f.right):
            return True

    # Disequality contradiction: t != t
    for f in branch.left:
        if isinstance(f, NotEq) and same_term(f.left, f.right):
            return True

    # Equality vs disequality contradiction
    left_eq = [
        (term_to_string(f.left), term_to_string(f.right))
        for f in branch.left if isinstance(f, Eq)
    ]

    left_neq = [
        (term_to_string(f.left), term_to_string(f.right))
        for f in branch.left if isinstance(f, NotEq)
    ]

    for a, b in left_eq:
        if (a, b) in left_neq or (b, a) in left_neq:
            return True

    return False


def fresh_constant(counter):
    return Const(f"c{counter}")


def prove_baseline(formula, timeout_seconds=5, max_steps=10000):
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
                left1 = [x for x in branch.left if x is not f] + [f.left]
                left2 = [x for x in branch.left if x is not f] + [f.right]

                branches.append(Branch(left1, list(branch.right), set(branch.used_instantiations)))
                branches.append(Branch(left2, list(branch.right), set(branch.used_instantiations)))
                changed = True
                break

            if isinstance(f, Implies):
                left_without = [x for x in branch.left if x is not f]

                b1 = Branch(list(left_without), list(branch.right) + [f.left], set(branch.used_instantiations))
                b2 = Branch(list(left_without) + [f.right], list(branch.right), set(branch.used_instantiations))

                branches.append(b1)
                branches.append(b2)
                changed = True
                break

            # IFF on LEFT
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

                b1 = Branch(list(branch.left), list(right_without) + [f.left], set(branch.used_instantiations))
                b2 = Branch(list(branch.left), list(right_without) + [f.right], set(branch.used_instantiations))

                branches.append(b1)
                branches.append(b2)
                changed = True
                break

            # IFF on RIGHT
            if isinstance(f, Iff):
                right_without = [x for x in branch.right if x is not f]

                b1 = Branch(list(branch.left), right_without + [Implies(f.left, f.right)], set(branch.used_instantiations))
                b2 = Branch(list(branch.left), right_without + [Implies(f.right, f.left)], set(branch.used_instantiations))

                branches.append(b1)
                branches.append(b2)
                changed = True
                break

        if changed:
            continue

        # ---------- Quantifier rules ----------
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

    print("Baseline results:")
    print("-----------------")

    for i, formula in enumerate(formulas, start=1):
        result, steps, runtime = prove_baseline(formula, timeout_seconds=15)

        print(f"{i}. {formula_to_string(formula)}")
        print(f"   Result: {result}")
        print(f"   Steps: {steps}")
        print(f"   Time: {runtime:.4f}s")