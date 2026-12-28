from dataclasses import fields, replace
from astdefs.node import Node
from astdefs.ast_nodes import Program


class Transformer:
    def transform(self, program: Program) -> Program:
        return Program(self._visit_value(program.stmts))

    def __getattr__(self, name):
        if name.startswith("visit_"):
            return self.generic_visit #not a call
        raise AttributeError(name)

    def generic_visit(self, node): # just visit all fields and replace if changed
        changes = {}
        for field in fields(node):
            # print(field)
            if not field.init:
                continue

            old = getattr(node, field.name)
            new = self._visit_value(old)
            if new is not old:
                changes[field.name] = new

        if not changes:
            return node

        new_node = replace(node, **changes)
        for field in fields(node):
            if not field.init:
                setattr(new_node, field.name, getattr(node, field.name))
        return new_node

    def _visit_value(self, value):
        if isinstance(value, Node): # Node
            return value.accept(self)
        if isinstance(value, list): # List of nodes
            new = [self._visit_value(v) for v in value]
            return value if all(a is b for a, b in zip(new, value)) else new
        return value # TOken, string, etc
