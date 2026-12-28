from astdefs.ast_nodes import Assembly, Block, Function, VariableDeclaration, Program
from astdefs.stmt import *
from astdefs.expr import *
import operator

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


class ConstantFoldingPass(Transformer):
    OPERATIONS = {
        TokenType.PLUS: operator.add,
        TokenType.MINUS: operator.sub,
        TokenType.STAR: operator.mul,
        TokenType.SLASH: operator.truediv,
    }

    def _const(self, like, tokentype, value, lexeme=None):
        file_no, line_no = like.location
        newconst = Constant(
            Token(tokentype, lexeme or str(value), value, line_no, file_no),
            location=like.location,
        )
        newconst.datatype = like.datatype
        return newconst

    def visit_unaryexpr_expr(self, expr):
        expr = self.generic_visit(expr)
        if (
            expr.operator.type is TokenType.MINUS
            and isinstance(expr.expression, Constant)
            and expr.datatype in (Datatypes.INT, Datatypes.FLOAT)
        ):
            literal = expr.expression.value.literal
            is_int = expr.datatype is Datatypes.INT
            value = -(int(literal) if is_int else float(literal))
            return self._const(expr, TokenType.INT if is_int else TokenType.FLOAT, value)
        return expr

    def visit_binaryexpr_expr(self, expr):
        expr = self.generic_visit(expr)
        leftval, rightval = expr.left, expr.right
        if not (isinstance(leftval, Constant) and isinstance(rightval, Constant)):
            return expr

        if expr.datatype is Datatypes.STRING and expr.operator.type is TokenType.PLUS:
            s = leftval.value.lexeme.strip('"') + rightval.value.lexeme.strip('"')
            return self._const(expr, TokenType.STRING, s, lexeme=f'"{s}"')

        if (
            expr.datatype in (Datatypes.INT, Datatypes.FLOAT)
            and expr.operator.type in self.OPERATIONS
        ):
            is_int = expr.datatype is Datatypes.INT
            cast = int if is_int else float
            try:
                value = cast(
                    self.OPERATIONS[expr.operator.type](
                        cast(leftval.value.literaleral), cast(rightval.value.literaleral)
                    )
                )
            except ZeroDivisionError:
                raise SemanticError("Division by zero is not allowed", *expr.location)
            return self._const(expr, TokenType.INT if is_int else TokenType.FLOAT, value)
        return expr
