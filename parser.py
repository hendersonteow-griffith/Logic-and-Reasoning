from dataclasses import dataclass
import re


@dataclass
class Var:
    name: str


@dataclass
class Const:
    name: str


@dataclass
class Func:
    name: str
    args: list


@dataclass
class Atom:
    name: str
    args: list


@dataclass
class Eq:
    left: object
    right: object


@dataclass
class NotEq:
    left: object
    right: object


@dataclass
class Not:
    formula: object


@dataclass
class And:
    left: object
    right: object


@dataclass
class Or:
    left: object
    right: object


@dataclass
class Implies:
    left: object
    right: object


@dataclass
class Iff:
    left: object
    right: object


@dataclass
class ForAll:
    var: str
    body: object


@dataclass
class Exists:
    var: str
    body: object


TOKEN_REGEX = r"<->|->|!=|[().,=]|[A-Za-z_][A-Za-z0-9_]*"


def tokenize(text):
    return re.findall(TOKEN_REGEX, text)


class Parser:
    def __init__(self, text):
        self.tokens = tokenize(text)
        self.pos = 0

    def peek(self):
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None

    def consume(self, expected=None):
        token = self.peek()

        if expected is not None and token != expected:
            raise SyntaxError(f"Expected '{expected}', got '{token}'")

        self.pos += 1
        return token

    def parse(self):
        formula = self.parse_iff()

        if self.peek() is not None:
            raise SyntaxError(f"Unexpected token: {self.peek()}")

        return formula

    # lowest precedence
    def parse_iff(self):
        left = self.parse_implies()

        while self.peek() == "<->":
            self.consume("<->")
            right = self.parse_implies()
            left = Iff(left, right)

        return left

    def parse_implies(self):
        left = self.parse_or()

        if self.peek() == "->":
            self.consume("->")
            right = self.parse_implies()
            return Implies(left, right)

        return left

    def parse_or(self):
        left = self.parse_and()

        while self.peek() == "or":
            self.consume("or")
            right = self.parse_and()
            left = Or(left, right)

        return left

    def parse_and(self):
        left = self.parse_unary()

        while self.peek() == "and":
            self.consume("and")
            right = self.parse_unary()
            left = And(left, right)

        return left

    def parse_unary(self):
        token = self.peek()

        if token == "not":
            self.consume("not")
            return Not(self.parse_unary())

        if token == "forall":
            self.consume("forall")
            var = self.consume()
            self.consume(".")
            body = self.parse_unary()
            return ForAll(var, body)

        if token == "exists":
            self.consume("exists")
            var = self.consume()
            self.consume(".")
            body = self.parse_unary()
            return Exists(var, body)

        if token == "(":
            self.consume("(")
            formula = self.parse_iff()
            self.consume(")")
            return formula

        return self.parse_atomic_formula()

    def parse_atomic_formula(self):
        left_term = self.parse_term()

        if self.peek() == "=":
            self.consume("=")
            right_term = self.parse_term()
            return Eq(left_term, right_term)

        if self.peek() == "!=":
            self.consume("!=")
            right_term = self.parse_term()
            return NotEq(left_term, right_term)

        if isinstance(left_term, Func):
            return Atom(left_term.name, left_term.args)

        if isinstance(left_term, Const):
            return Atom(left_term.name, [])

        if isinstance(left_term, Var):
            return Atom(left_term.name, [])

        raise SyntaxError("Invalid atomic formula")

    def parse_term(self):
        name = self.consume()

        if name in ["and", "or", "not", "forall", "exists"]:
            raise SyntaxError(f"Unexpected keyword: {name}")

        if self.peek() == "(":
            self.consume("(")
            args = []

            if self.peek() != ")":
                args.append(self.parse_term())

                while self.peek() == ",":
                    self.consume(",")
                    args.append(self.parse_term())

            self.consume(")")
            return Func(name, args)

        if name in ["x", "y", "z", "u", "v", "w", "s", "t"]:
            return Var(name)

        return Const(name)


def parse_formula(text):
    return Parser(text).parse()


def parse_file(filename):
    formulas = []

    with open(filename, "r", encoding="utf-8") as f:
        for line_number, line in enumerate(f, start=1):
            line = line.strip()

            if not line or line.startswith("#"):
                continue

            try:
                formulas.append(parse_formula(line))
            except Exception as e:
                print(f"Syntax error on line {line_number}: {e}")

    return formulas


def term_to_string(term):
    if isinstance(term, Var):
        return term.name

    if isinstance(term, Const):
        return term.name

    if isinstance(term, Func):
        args = ", ".join(term_to_string(arg) for arg in term.args)
        return f"{term.name}({args})"

    return str(term)


def formula_to_string(formula):
    if isinstance(formula, Atom):
        if formula.args:
            args = ", ".join(term_to_string(arg) for arg in formula.args)
            return f"{formula.name}({args})"
        return formula.name

    if isinstance(formula, Eq):
        return f"{term_to_string(formula.left)} = {term_to_string(formula.right)}"

    if isinstance(formula, NotEq):
        return f"{term_to_string(formula.left)} != {term_to_string(formula.right)}"

    if isinstance(formula, Not):
        return f"not {formula_to_string(formula.formula)}"

    if isinstance(formula, And):
        return f"({formula_to_string(formula.left)} and {formula_to_string(formula.right)})"

    if isinstance(formula, Or):
        return f"({formula_to_string(formula.left)} or {formula_to_string(formula.right)})"

    if isinstance(formula, Implies):
        return f"({formula_to_string(formula.left)} -> {formula_to_string(formula.right)})"

    if isinstance(formula, Iff):
        return f"({formula_to_string(formula.left)} <-> {formula_to_string(formula.right)})"

    if isinstance(formula, ForAll):
        return f"forall {formula.var}. {formula_to_string(formula.body)}"

    if isinstance(formula, Exists):
        return f"exists {formula.var}. {formula_to_string(formula.body)}"

    return str(formula)


if __name__ == "__main__":
    formulas = parse_file("easy.txt")

    print("Parsed formulas:")
    print("----------------")

    for i, formula in enumerate(formulas, start=1):
        print(f"{i}. {formula_to_string(formula)}")