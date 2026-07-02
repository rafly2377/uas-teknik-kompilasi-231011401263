"""
=====================================================================
 SIMULATOR TAHAPAN KOMPILASI UNTUK KONSTRUKSI: WHILE LOOP
 UAS - Teori Bahasa & Otomata / Kompilasi
=====================================================================

Tahapan yang disimulasikan:
    1. Analisis Leksikal   -> memecah source code menjadi token
    2. Analisis Sintaksis   -> membentuk Abstract Syntax Tree (AST)
    3. Analisis Semantik    -> validasi deklarasi variabel & tipe data
    4. Generasi Kode Antara -> menghasilkan Three-Address Code (TAC)

Konstruksi yang didukung (grammar sederhana, BNF):

    <program>    ::= <statement>*
    <statement>  ::= <decl_stmt> | <assign_stmt> | <while_stmt>
    <decl_stmt>  ::= "int" <id> ";"
                    | "int" <id> "=" <expr> ";"
    <assign_stmt>::= <id> "=" <expr> ";"
    <while_stmt> ::= "while" "(" <condition> ")" "{" <statement>* "}"
    <condition>  ::= <expr> <relop> <expr>
    <expr>       ::= <term> (("+" | "-") <term>)*
    <term>       ::= <id> | <number>
    <relop>      ::= "<" | ">" | "<=" | ">=" | "==" | "!="
=====================================================================
"""

import re


# =====================================================================
# 1. ANALISIS LEKSIKAL (LEXER)
# =====================================================================

TOKEN_SPEC = [
    ("NUMBER",   r"\d+"),
    ("INT",      r"\bint\b"),
    ("WHILE",    r"\bwhile\b"),
    ("ID",       r"[A-Za-z_][A-Za-z0-9_]*"),
    ("RELOP",    r"==|!=|<=|>=|<|>"),
    ("ASSIGN",   r"="),
    ("PLUS",     r"\+"),
    ("MINUS",    r"-"),
    ("LPAREN",   r"\("),
    ("RPAREN",   r"\)"),
    ("LBRACE",   r"\{"),
    ("RBRACE",   r"\}"),
    ("SEMI",     r";"),
    ("SKIP",     r"[ \t\n]+"),
    ("MISMATCH", r"."),
]

TOKEN_REGEX = re.compile("|".join(f"(?P<{name}>{pat})" for name, pat in TOKEN_SPEC))


class Token:
    def __init__(self, type_, value, pos):
        self.type = type_
        self.value = value
        self.pos = pos

    def __repr__(self):
        return f"<{self.type}:{self.value}>"


class LexicalError(Exception):
    pass


def tokenize(source_code):
    """Tahap 1: Analisis Leksikal -> mengubah source code menjadi daftar token."""
    tokens = []
    for match in TOKEN_REGEX.finditer(source_code):
        kind = match.lastgroup
        value = match.group()
        pos = match.start()
        if kind == "SKIP":
            continue
        if kind == "MISMATCH":
            raise LexicalError(f"Karakter tak dikenal '{value}' pada posisi {pos}")
        tokens.append(Token(kind, value, pos))
    tokens.append(Token("EOF", None, len(source_code)))
    return tokens


# =====================================================================
# 2. ANALISIS SINTAKSIS (PARSER) -> AST
# =====================================================================

class ASTNode:
    """Node dasar AST. repr() dipakai untuk mencetak pohon secara terstruktur."""
    pass


class Program(ASTNode):
    def __init__(self, statements):
        self.statements = statements

    def __repr__(self, indent=0):
        pad = "  " * indent
        s = f"{pad}Program\n"
        for st in self.statements:
            s += st.__repr__(indent + 1)
        return s


class DeclStmt(ASTNode):
    def __init__(self, name, expr):
        self.name = name
        self.expr = expr  # None jika tanpa inisialisasi

    def __repr__(self, indent=0):
        pad = "  " * indent
        s = f"{pad}DeclStmt(int {self.name})\n"
        if self.expr:
            s += f"{pad}  init =\n" + self.expr.__repr__(indent + 2)
        return s


class AssignStmt(ASTNode):
    def __init__(self, name, expr):
        self.name = name
        self.expr = expr

    def __repr__(self, indent=0):
        pad = "  " * indent
        s = f"{pad}AssignStmt({self.name} =)\n"
        s += self.expr.__repr__(indent + 1)
        return s


class WhileStmt(ASTNode):
    def __init__(self, condition, body):
        self.condition = condition
        self.body = body  # list of statements

    def __repr__(self, indent=0):
        pad = "  " * indent
        s = f"{pad}WhileStmt\n{pad}  condition =\n"
        s += self.condition.__repr__(indent + 2)
        s += f"{pad}  body =\n"
        for st in self.body:
            s += st.__repr__(indent + 2)
        return s


class BinOp(ASTNode):
    def __init__(self, op, left, right):
        self.op = op
        self.left = left
        self.right = right

    def __repr__(self, indent=0):
        pad = "  " * indent
        s = f"{pad}BinOp({self.op})\n"
        s += self.left.__repr__(indent + 1)
        s += self.right.__repr__(indent + 1)
        return s


class Identifier(ASTNode):
    def __init__(self, name):
        self.name = name

    def __repr__(self, indent=0):
        return "  " * indent + f"Identifier({self.name})\n"


class Number(ASTNode):
    def __init__(self, value):
        self.value = int(value)

    def __repr__(self, indent=0):
        return "  " * indent + f"Number({self.value})\n"


class SyntaxErrorCompiler(Exception):
    pass


class Parser:
    """Recursive-descent parser sederhana sesuai grammar BNF di atas."""

    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def current(self):
        return self.tokens[self.pos]

    def eat(self, type_):
        tok = self.current()
        if tok.type != type_:
            raise SyntaxErrorCompiler(
                f"Diharapkan token '{type_}' tetapi ditemukan '{tok.type}' ({tok.value}) "
                f"pada posisi {tok.pos}"
            )
        self.pos += 1
        return tok

    def parse_program(self):
        statements = []
        while self.current().type != "EOF":
            statements.append(self.parse_statement())
        return Program(statements)

    def parse_statement(self):
        tok = self.current()
        if tok.type == "INT":
            return self.parse_decl()
        elif tok.type == "WHILE":
            return self.parse_while()
        elif tok.type == "ID":
            return self.parse_assign()
        else:
            raise SyntaxErrorCompiler(f"Statement tidak dikenal mulai dari token {tok}")

    def parse_decl(self):
        self.eat("INT")
        name = self.eat("ID").value
        expr = None
        if self.current().type == "ASSIGN":
            self.eat("ASSIGN")
            expr = self.parse_expr()
        self.eat("SEMI")
        return DeclStmt(name, expr)

    def parse_assign(self):
        name = self.eat("ID").value
        self.eat("ASSIGN")
        expr = self.parse_expr()
        self.eat("SEMI")
        return AssignStmt(name, expr)

    def parse_while(self):
        self.eat("WHILE")
        self.eat("LPAREN")
        condition = self.parse_condition()
        self.eat("RPAREN")
        self.eat("LBRACE")
        body = []
        while self.current().type != "RBRACE":
            body.append(self.parse_statement())
        self.eat("RBRACE")
        return WhileStmt(condition, body)

    def parse_condition(self):
        left = self.parse_expr()
        op = self.eat("RELOP").value
        right = self.parse_expr()
        return BinOp(op, left, right)

    def parse_expr(self):
        node = self.parse_term()
        while self.current().type in ("PLUS", "MINUS"):
            op = self.eat(self.current().type).value
            right = self.parse_term()
            node = BinOp(op, node, right)
        return node

    def parse_term(self):
        tok = self.current()
        if tok.type == "ID":
            self.eat("ID")
            return Identifier(tok.value)
        elif tok.type == "NUMBER":
            self.eat("NUMBER")
            return Number(tok.value)
        else:
            raise SyntaxErrorCompiler(f"Term tidak valid: {tok}")


# =====================================================================
# 3. ANALISIS SEMANTIK
# =====================================================================

class SemanticError(Exception):
    pass


class SemanticAnalyzer:
    """
    Melakukan dua pengecekan dasar:
      a. Variabel harus dideklarasikan (dengan 'int') sebelum dipakai/di-assign.
      b. Tidak boleh ada deklarasi ganda untuk nama variabel yang sama.
    Simbol disimpan dalam symbol table sederhana: {nama_variabel: tipe}.
    """

    def __init__(self):
        self.symbol_table = {}

    def analyze(self, program: Program):
        for stmt in program.statements:
            self.check_stmt(stmt)
        return self.symbol_table

    def check_stmt(self, stmt):
        if isinstance(stmt, DeclStmt):
            if stmt.name in self.symbol_table:
                raise SemanticError(f"Variabel '{stmt.name}' sudah dideklarasikan sebelumnya.")
            self.symbol_table[stmt.name] = "int"
            if stmt.expr:
                self.check_expr(stmt.expr)

        elif isinstance(stmt, AssignStmt):
            if stmt.name not in self.symbol_table:
                raise SemanticError(f"Variabel '{stmt.name}' belum dideklarasikan.")
            self.check_expr(stmt.expr)

        elif isinstance(stmt, WhileStmt):
            self.check_expr(stmt.condition)
            for s in stmt.body:
                self.check_stmt(s)

    def check_expr(self, expr):
        if isinstance(expr, Identifier):
            if expr.name not in self.symbol_table:
                raise SemanticError(f"Variabel '{expr.name}' belum dideklarasikan.")
        elif isinstance(expr, Number):
            pass  # tipe int, selalu valid
        elif isinstance(expr, BinOp):
            self.check_expr(expr.left)
            self.check_expr(expr.right)


# =====================================================================
# 4. GENERASI KODE ANTARA (THREE-ADDRESS CODE / TAC)
# =====================================================================

class TACGenerator:
    """
    Menelusuri AST (post-order untuk ekspresi) dan menghasilkan TAC.
    Pola while-loop klasik:

        L_start:
            ifFalse <cond> goto L_end
            <body TAC>
            goto L_start
        L_end:
    """

    def __init__(self):
        self.temp_count = 0
        self.label_count = 0
        self.code = []

    def new_temp(self):
        self.temp_count += 1
        return f"t{self.temp_count}"

    def new_label(self):
        self.label_count += 1
        return f"L{self.label_count}"

    def emit(self, instr):
        self.code.append(instr)

    def generate(self, program: Program):
        for stmt in program.statements:
            self.gen_stmt(stmt)
        return self.code

    def gen_stmt(self, stmt):
        if isinstance(stmt, DeclStmt):
            if stmt.expr:
                result = self.gen_expr(stmt.expr)
                self.emit(f"{stmt.name} = {result}")

        elif isinstance(stmt, AssignStmt):
            result = self.gen_expr(stmt.expr)
            self.emit(f"{stmt.name} = {result}")

        elif isinstance(stmt, WhileStmt):
            l_start = self.new_label()
            l_end = self.new_label()
            self.emit(f"{l_start}:")
            cond_result = self.gen_expr(stmt.condition)
            self.emit(f"ifFalse {cond_result} goto {l_end}")
            for s in stmt.body:
                self.gen_stmt(s)
            self.emit(f"goto {l_start}")
            self.emit(f"{l_end}:")

    def gen_expr(self, expr):
        """Mengembalikan nama variabel/konstanta/temp yang menyimpan hasil ekspresi."""
        if isinstance(expr, Identifier):
            return expr.name
        elif isinstance(expr, Number):
            return str(expr.value)
        elif isinstance(expr, BinOp):
            left = self.gen_expr(expr.left)
            right = self.gen_expr(expr.right)
            t = self.new_temp()
            self.emit(f"{t} = {left} {expr.op} {right}")
            return t


# =====================================================================
# PIPELINE UTAMA
# =====================================================================

class WhileCompiler:
    def __init__(self, source_code):
        self.source_code = source_code

    def compile(self, verbose=True):
        # 1. Leksikal
        tokens = tokenize(self.source_code)
        if verbose:
            print("=" * 70)
            print("TAHAP 1: ANALISIS LEKSIKAL (TOKENISASI)")
            print("=" * 70)
            for t in tokens:
                if t.type != "EOF":
                    print(f"  {t}")

        # 2. Sintaksis -> AST
        parser = Parser(tokens)
        ast = parser.parse_program()
        if verbose:
            print("\n" + "=" * 70)
            print("TAHAP 2: ANALISIS SINTAKSIS (ABSTRACT SYNTAX TREE)")
            print("=" * 70)
            print(ast.__repr__())

        # 3. Semantik
        semantic = SemanticAnalyzer()
        symbol_table = semantic.analyze(ast)
        if verbose:
            print("=" * 70)
            print("TAHAP 3: ANALISIS SEMANTIK")
            print("=" * 70)
            print("  Status: VALID - semua variabel terdeklarasi dengan benar.")
            print("  Symbol Table:")
            for name, typ in symbol_table.items():
                print(f"    {name} : {typ}")

        # 4. Generasi TAC
        tacgen = TACGenerator()
        tac = tacgen.generate(ast)
        if verbose:
            print("\n" + "=" * 70)
            print("TAHAP 4: GENERASI KODE ANTARA (THREE-ADDRESS CODE)")
            print("=" * 70)
            for line in tac:
                print(f"  {line}")

        return {
            "tokens": tokens,
            "ast": ast,
            "symbol_table": symbol_table,
            "tac": tac,
        }


# =====================================================================
# CONTOH PENGGUNAAN
# =====================================================================

if __name__ == "__main__":
    source = """
    int i = 0;
    int sum = 0;
    while (i < 10) {
        sum = sum + i;
        i = i + 1;
    }
    """

    print("SOURCE CODE INPUT:")
    print(source)

    compiler = WhileCompiler(source)
    result = compiler.compile(verbose=True)

    print("\n" + "=" * 70)
    print("CONTOH KASUS ERROR SEMANTIK (variabel belum dideklarasikan)")
    print("=" * 70)
    bad_source = """
    while (x < 5) {
        x = x + 1;
    }
    """
    try:
        WhileCompiler(bad_source).compile(verbose=False)
    except SemanticError as e:
        print(f"  SemanticError tertangkap: {e}")
