from dataclasses import replace

from astdefs.ast_nodes import Function, Program
from astdefs.stmt import FunctionDeclarationStmt
from middleend.transformer import Transformer

class DeadFunctionEliminationPass(Transformer):
    def __init__(self, call_graph):
        self.call_graph = call_graph
        self.reachable = self._compute_reachable()

    def _compute_reachable(self) -> set[str]:
        reachable = set()
        worklist = list(self.call_graph.get("<global>", set()))
        while worklist:
            name = worklist.pop()
            if name in reachable:
                continue
            reachable.add(name)
            worklist.extend(self.call_graph.get(name, set()))
        return reachable

    def _is_dead(self, func_name: str) -> bool:
        return func_name not in self.reachable

    def _live(self, stmts):
        return [s for s in stmts
                if not (isinstance(s, (Function, FunctionDeclarationStmt))
                        and s.name not in self.reachable)]

    def transform(self, program):
        return Program(self._visit_value(self._live(program.stmts)))

    def visit_block_stmts(self, b):
        return self.generic_visit(replace(b, body=self._live(b.body)))