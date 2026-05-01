import random
import re

random.seed(42)

def normalize_variables(formula):
    """Normalize variable names to reduce simple duplicates."""
    var_map = {}
    next_var = ord('a')
    
    def replace_var(match):
        nonlocal next_var
        var = match.group(0)
        if var not in var_map:
            var_map[var] = chr(next_var)
            next_var += 1
        return var_map[var]
    
    normalized = re.sub(r'\b[a-bstu-z]\b', replace_var, formula)
    return normalized

class FormulaGenerator:
    def __init__(self):
        self.predicates = ['P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W']
        self.functions = ['f', 'g', 'h']
        self.vars = ['x', 'y', 'z', 'w', 'u', 'v', 's', 't', 'a', 'b']
        self.ops_binary = ['and', 'or', '->', '<->']
        self.formulas = set()
        self.normalized_seen = set()
    
    def add_formula(self, formula):
        """Add formula if it's semantically unique."""
        normalized = normalize_variables(formula)
        if normalized not in self.normalized_seen and formula not in self.formulas:
            self.normalized_seen.add(normalized)
            self.formulas.add(formula)
            return True
        return False
    
    def atom(self, pred, args):
        return f"{pred}({','.join(args)})"
    
    def neg(self, formula):
        return f"not {formula}"
    
    def binary_op(self, left, op, right):
        return f"({left} {op} {right})"
    
    def quantified(self, q, var, formula):
        return f"{q} {var}. {formula}"
    
    def eq(self, left, right):
        return f"{left} = {right}"
    
    def neq(self, left, right):
        return f"{left} != {right}"
    
    def func_app(self, func, var):
        return f"{func}({var})"
    
    def generate_complex_chains(self):
        """5-7 levels of nested quantifiers."""
        count = 0
        while count < 50:
            depth = random.randint(5, 7)
            q_pattern = [random.choice(['forall', 'exists']) for _ in range(depth)]
            var_list = self.vars[:depth]
            
            body_pred = random.choice(self.predicates[:4])
            body_vars = random.sample(var_list[:4], min(3, len(var_list)))
            body = self.atom(body_pred, body_vars)
            
            if len(body_vars) >= 2 and random.random() > 0.4:
                other_pred = random.choice(self.predicates[1:4])
                other_vars = [random.choice(body_vars)]
                body = self.binary_op(body, random.choice(self.ops_binary), 
                                     self.atom(other_pred, other_vars))
            
            formula = body
            for i in range(depth - 1, -1, -1):
                formula = self.quantified(q_pattern[i], var_list[i], formula)
            
            if self.add_formula(formula):
                count += 1
    
    def generate_alternating_quantifiers(self):
        """Forall-Exists-Forall patterns."""
        count = 0
        patterns = [
            ['forall', 'exists', 'forall', 'exists'],
            ['exists', 'forall', 'exists', 'forall'],
            ['forall', 'forall', 'exists', 'exists'],
            ['exists', 'exists', 'forall', 'forall'],
        ]
        
        while count < 60:
            q_pattern = random.choice(patterns)
            var_list = self.vars[:len(q_pattern)]
            
            p1 = self.atom(random.choice(self.predicates[:3]), [var_list[0]])
            p2 = self.atom(random.choice(self.predicates[1:4]), [var_list[1]])
            p3 = self.atom(random.choice(self.predicates[2:5]), [var_list[-1]])
            
            body = self.binary_op(
                self.binary_op(p1, random.choice(self.ops_binary), p2),
                random.choice(self.ops_binary),
                p3
            )
            
            formula = body
            for i in range(len(q_pattern) - 1, -1, -1):
                formula = self.quantified(q_pattern[i], var_list[i], formula)
            
            if self.add_formula(formula):
                count += 1
    
    def generate_function_heavy(self):
        """Formulas with function applications."""
        count = 0
        while count < 80:
            depth = random.randint(2, 4)
            q_pattern = [random.choice(['forall', 'exists']) for _ in range(depth)]
            var_list = self.vars[:depth]
            
            func = random.choice(self.functions)
            pred = random.choice(self.predicates[:4])
            
            f_vars = [self.func_app(func, v) if random.random() > 0.5 else v 
                     for v in var_list[:2]]
            
            body = self.atom(pred, f_vars + [var_list[-1]] if len(var_list) > len(f_vars) else f_vars)
            
            if random.random() > 0.4 and len(var_list) >= 2:
                body = self.binary_op(
                    body,
                    random.choice(self.ops_binary[:3]),
                    self.eq(self.func_app(func, var_list[0]), var_list[1])
                )
            
            formula = body
            for i in range(depth - 1, -1, -1):
                formula = self.quantified(q_pattern[i], var_list[i], formula)
            
            if self.add_formula(formula):
                count += 1
    
    def generate_equality_inequality_formulas(self):
        """Equality/inequality constraints."""
        count = 0
        while count < 70:
            depth = random.randint(2, 5)
            q_pattern = [random.choice(['forall', 'exists']) for _ in range(depth)]
            var_list = self.vars[:depth]
            
            body_parts = []
            for i in range(min(3, len(var_list) - 1)):
                if random.random() > 0.5:
                    body_parts.append(self.eq(var_list[i], var_list[i+1]))
                else:
                    body_parts.append(self.neq(var_list[i], var_list[i+1]))
            
            if body_parts:
                body = body_parts[0]
                for part in body_parts[1:]:
                    body = self.binary_op(body, random.choice(self.ops_binary), part)
            else:
                body = self.atom(self.predicates[0], [var_list[0]])
            
            if random.random() > 0.3:
                pred = random.choice(self.predicates[:3])
                pred_formula = self.atom(pred, [var_list[random.randint(0, len(var_list)-1)]])
                body = self.binary_op(body, random.choice(self.ops_binary), pred_formula)
            
            formula = body
            for i in range(depth - 1, -1, -1):
                formula = self.quantified(q_pattern[i], var_list[i], formula)
            
            if self.add_formula(formula):
                count += 1
    
    def generate_negation_heavy(self):
        """Complex negation patterns."""
        count = 0
        while count < 70:
            depth = random.randint(2, 4)
            q_pattern = [random.choice(['forall', 'exists']) for _ in range(depth)]
            var_list = self.vars[:depth]
            
            p1 = self.atom(random.choice(self.predicates[:3]), [var_list[0]])
            p2 = self.atom(random.choice(self.predicates[1:4]), [var_list[-1]])
            
            if random.randint(1, 2) == 1:
                body = self.binary_op(self.neg(p1), random.choice(self.ops_binary), p2)
            else:
                body = self.neg(self.binary_op(p1, random.choice(self.ops_binary), p2))
            
            if random.random() > 0.5 and len(var_list) >= 3:
                p3 = self.atom(random.choice(self.predicates[2:5]), [var_list[1], var_list[2]])
                body = self.binary_op(body, random.choice(self.ops_binary), p3)
            
            formula = body
            for i in range(depth - 1, -1, -1):
                formula = self.quantified(q_pattern[i], var_list[i], formula)
            
            if self.add_formula(formula):
                count += 1
    
    def generate_biconditional_heavy(self):
        """Biconditionals with complex structures."""
        count = 0
        while count < 60:
            depth = random.randint(2, 5)
            q_pattern = [random.choice(['forall', 'exists']) for _ in range(depth)]
            var_list = self.vars[:depth]
            
            left = self.atom(random.choice(self.predicates[:3]), [var_list[0]])
            right = self.atom(random.choice(self.predicates[1:4]), [var_list[-1]])
            
            if random.random() > 0.4 and len(var_list) >= 2:
                left = self.binary_op(left, random.choice(self.ops_binary[:2]), 
                                     self.atom(self.predicates[random.randint(0,3)], [var_list[1]]))
            
            body = self.binary_op(left, '<->', right)
            
            formula = body
            for i in range(depth - 1, -1, -1):
                formula = self.quantified(q_pattern[i], var_list[i], formula)
            
            if self.add_formula(formula):
                count += 1
    
    def generate_implication_chains(self):
        """Chained implications: P->Q->R->S."""
        count = 0
        while count < 50:
            num_implications = random.randint(3, 5)
            predicates = [random.choice(self.predicates) for _ in range(num_implications)]
            var_list = self.vars[:num_implications]
            
            body = self.atom(predicates[0], [var_list[0]])
            for i in range(1, num_implications):
                body = self.binary_op(body, '->', self.atom(predicates[i], [var_list[i]]))
            
            q_pattern = [random.choice(['forall', 'exists']) for _ in range(num_implications)]
            formula = body
            for i in range(num_implications - 1, -1, -1):
                formula = self.quantified(q_pattern[i], var_list[i], formula)
            
            if self.add_formula(formula):
                count += 1
    
    def generate_mixed_patterns(self):
        """Diverse mixed patterns."""
        count = 0
        while count < 100:
            depth = random.randint(3, 6)
            var_list = self.vars[:depth]
            q_pattern = [random.choice(['forall', 'exists']) for _ in range(depth)]
            
            num_predicates = random.randint(2, min(4, depth))
            predicates = [random.choice(self.predicates) for _ in range(num_predicates)]
            
            body_atoms = []
            for pred in predicates:
                num_args = random.randint(1, min(3, depth))
                args = random.sample(var_list, min(num_args, len(var_list)))
                body_atoms.append(self.atom(pred, args))
            
            body = body_atoms[0]
            for atom in body_atoms[1:]:
                body = self.binary_op(body, random.choice(self.ops_binary), atom)
            
            if random.random() > 0.6:
                body = self.neg(body)
            
            formula = body
            for i in range(depth - 1, -1, -1):
                formula = self.quantified(q_pattern[i], var_list[i], formula)
            
            if self.add_formula(formula):
                count += 1
    
    def generate(self, target_count=500):
        self.generate_complex_chains()
        self.generate_alternating_quantifiers()
        self.generate_function_heavy()
        self.generate_equality_inequality_formulas()
        self.generate_negation_heavy()
        self.generate_biconditional_heavy()
        self.generate_implication_chains()
        self.generate_mixed_patterns()
        
        while len(self.formulas) < target_count:
            self.generate_mixed_patterns()
        
        return sorted(list(self.formulas))[:target_count]

if __name__ == "__main__":
    gen = FormulaGenerator()
    formulas = gen.generate(500)
    
    with open("hard_formulas.txt", "w") as f:
        for formula in formulas:
            f.write(formula + "\n")
    
    print(f"Generated {len(formulas)} unique hard formulas")
    print(f"Semantic uniqueness: {len(gen.normalized_seen)} distinct normalized forms")
