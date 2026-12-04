import ast
import operator
import sys
from pathlib import Path

OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Gt: operator.gt,
    ast.Lt: operator.lt,
    ast.GtE: operator.ge,
    ast.LtE: operator.le,
}

class ULAError(Exception):
    pass


class Parser:
    def __init__(self, source):
        self.lines = [
            (n, s.strip())
            for n, s in enumerate(source.splitlines(), 1)
            if s.strip() and not s.strip().startswith("#")
        ]
        self.pos = 0

    def parse(self):
        result = self.block()
        if self.pos != len(self.lines):
            n, _ = self.lines[self.pos]
            raise ULAError(f"Line {n}: Unexpected end or else")
        return result

    def block(self):
        result = []

        while self.pos < len(self.lines):
            n, line = self.lines[self.pos]

            if line in ("end", "else"):
                break

            self.pos += 1
            cmd, _, arg = line.partition(" ")

            if cmd in ("if", "repeat"):
                body = self.block()
                other = []

                if (cmd == "if" and
                    self.pos < len(self.lines) and
                    self.lines[self.pos][1] == "else"):
                    self.pos += 1
                    other = self.block()

                if (self.pos >= len(self.lines) or
                    self.lines[self.pos][1] != "end"):
                    raise ULAError(f"Line {n}: Missing end")

                self.pos += 1
                result.append((n, cmd, arg, body, other))

            elif cmd in ("let", "print", "input"):
                result.append((n, cmd, arg, [], []))

            else:
                raise ULAError(f"Line {n}: Unknown command {cmd}")

        return result


class Interpreter:
    def __init__(self):
        self.variables = {}

    def evaluate(self, expression):
        return self.visit(
            ast.parse(expression.strip(), mode="eval").body
        )

    def visit(self, node):
        if isinstance(node, ast.Constant):
            if type(node.value) in (int, float, str, bool):
                return node.value

        if isinstance(node, ast.Name):
            if node.id not in self.variables:
                raise ULAError(f"Undefined variable: {node.id}")
            return self.variables[node.id]

        if isinstance(node, ast.BinOp):
            return OPS[type(node.op)](
                self.visit(node.left),
                self.visit(node.right)
            )

        if isinstance(node, ast.UnaryOp):
            if isinstance(node.op, ast.USub):
                return -self.visit(node.operand)
            if isinstance(node.op, ast.Not):
                return not self.visit(node.operand)

        if isinstance(node, ast.Compare):
            left = self.visit(node.left)
            for op, right_node in zip(
                node.ops, node.comparators
            ):
                right = self.visit(right_node)
                if not OPS[type(op)](left, right):
                    return False
                left = right
            return True

        raise ULAError("Unsupported expression")

    def execute(self, commands):
        for n, cmd, arg, body, other in commands:
            try:
                if cmd == "let":
                    name, value = arg.split("=", 1)
                    name = name.strip()

                    if not name.isidentifier():
                        raise ULAError("Invalid variable")

                    self.variables[name] = self.evaluate(value)

                elif cmd == "print":
                    print(self.evaluate(arg))

                elif cmd == "input":
                    name = arg.strip()
                    if not name.isidentifier():
                        raise ULAError("Invalid variable")
                    self.variables[name] = input(name + ": ")

                elif cmd == "if":
                    if self.evaluate(arg):
                        self.execute(body)
                    else:
                        self.execute(other)

                elif cmd == "repeat":
                    count = self.evaluate(arg)
                    if type(count) is not int:
                        raise ULAError("Repeat requires integer")
                    if not 0 <= count <= 10000:
                        raise ULAError("Invalid repeat count")
                    for _ in range(count):
                        self.execute(body)

            except Exception as exc:
                raise ULAError(f"Line {n}: {exc}") from exc

    def run(self, source):
        self.execute(Parser(source).parse())


def main():
    if len(sys.argv) != 2:
        print("Usage: ula <file.ula>")
        return 1

    try:
        source = Path(sys.argv[1]).read_text(
            encoding="utf-8-sig"
        )
        Interpreter().run(source)
        return 0

    except Exception as exc:
        print("ULA Error:", exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
