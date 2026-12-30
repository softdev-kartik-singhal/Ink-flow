import keyword
import operator
import re
from dataclasses import dataclass
from typing import Callable

OPS: dict[str, Callable[[int, int], int]] = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "//": operator.floordiv,
    "%": operator.mod,
}
CMP: dict[str, Callable[[int, int], bool]] = {
    "==": operator.eq,
    "!=": operator.ne,
    "<": operator.lt,
    ">": operator.gt,
    "<=": operator.le,
    ">=": operator.ge,
}


def identifier(value: object) -> str:
    if (
        not isinstance(value, str)
        or not re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,31}", value)
        or keyword.iskeyword(value)
    ):
        raise ValueError("invalid identifier")
    return value


def bounded(value: object) -> int:
    if type(value) is not int or abs(value) > 10**9:
        raise ValueError("integer limit or type")
    return value


@dataclass(frozen=True)
class Expr:
    token: str
    children: tuple["Expr", ...] = ()

    def names(self) -> set[str]:
        if self.children:
            return set().union(*(child.names() for child in self.children))
        return set() if self.token.isdigit() else {self.token}

    def compute(self, env: dict[str, int]) -> int:
        if not self.children:
            return int(self.token) if self.token.isdigit() else env[self.token]
        a, b = (child.compute(env) for child in self.children)
        if self.token in CMP:
            return CMP[self.token](a, b)
        if self.token in ("//", "%") and b == 0:
            raise ValueError("zero divisor")
        return bounded(OPS[self.token](a, b))


def parse(source: object, decision: bool) -> Expr:
    if not isinstance(source, str) or len(source) > 128:
        raise ValueError("invalid expression length or type")
    tokens = [
        t
        for t in re.findall(
            r"[A-Za-z][A-Za-z0-9_]*|[0-9]+|//|==|!=|<=|>=|.", source, re.S
        )
        if t != " "
    ]
    tokens.reverse()

    def peek() -> str:
        return tokens[-1] if tokens else ""

    def atom() -> Expr:
        negative = peek() == "-"
        if negative:
            tokens.pop()
        if not tokens:
            raise ValueError("expected operand")
        t = tokens.pop()
        if t == "(":
            result = total()
            if peek() != ")":
                raise ValueError("expected )")
            tokens.pop()
        elif t.isascii() and t.isdigit():
            if len(t) > 10:
                raise ValueError("literal too long")
            result = Expr(str(bounded(int(t))))
        else:
            result = Expr(identifier(t))
        return Expr("-", (Expr("0"), result)) if negative else result

    def chain(operand: Callable[[], Expr], ops: tuple[str, ...]) -> Expr:
        left = operand()
        while peek() in ops:
            left = Expr(tokens.pop(), (left, operand()))
        return left

    def term() -> Expr:
        return chain(atom, ("*", "//", "%"))

    def total() -> Expr:
        return chain(term, ("+", "-"))

    result = total()
    if decision:
        if peek() not in CMP:
            raise ValueError("expected comparison")
        result = Expr(tokens.pop(), (result, total()))
    if tokens:
        raise ValueError("unexpected token")
    return result
