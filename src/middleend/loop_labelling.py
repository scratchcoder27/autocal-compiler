from dataclasses import replace
from astdefs.ast_nodes import Assembly, Block, Function, VariableDeclaration, Program
from astdefs.stmt import *
from astdefs.expr import *
from middleend.transformer import Transformer


class SemanticError(Exception):
    def __init__(
        self,
        message: str,
        file_no: int | None = None,
        line_no: int | None = None,
    ):
        super().__init__(message)
        self.file_no = file_no
        self.line_no = line_no


class LoopLabellingPass(Transformer):
    def __init__(self):
        self.counter = 0
        self.loops, self.breakables = [], []

    def _loop(self, stmt):
        self.counter += 1
        label = self.counter
        cond = stmt.condition.accept(self)
        self.loops.append(label)
        self.breakables.append(label)
        body = stmt.body.accept(self)
        self.loops.pop()
        self.breakables.pop()
        return replace(stmt, condition=cond, body=body, label=label)

    visit_while_stmt = visit_dowhile_stmt = _loop  # why repeat yourself?

    def visit_switch_stmt(self, stmt):
        self.counter += 1
        self.breakables.append(self.counter)
        try:
            return self.generic_visit(stmt)
        finally:
            self.breakables.pop()

    def visit_break_stmt(self, stmt):
        if stmt.label:
            return stmt
        if not self.breakables:
            raise SemanticError(
                "Could not find matching loop or switch for break statement",
                *stmt.location
            )
        return replace(stmt, label=self.breakables[-1])

    def visit_continue_stmt(self, stmt):
        if stmt.label:
            return stmt
        if not self.loops:
            raise SemanticError(
                "Could not find matching loop for continue statement", *stmt.location
            )
        return replace(stmt, label=self.loops[-1])
