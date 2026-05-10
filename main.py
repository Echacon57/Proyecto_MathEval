import re
import math


# --- 1. LÉXICO ---
class Token:
    def __init__(self, tipo, valor, linea, columna):
        self.tipo, self.valor, self.linea, self.columna = tipo, valor, linea, columna

    def __repr__(self): return f"[{self.tipo}: {self.valor}]"


class AnalizadorLexico:
    def __init__(self):
        self.patrones = [
            ('NUM', r'\d+(\.\d+)?'), ('SQRT', r'sqrt\b'), ('ID', r'[A-Za-z_]\w*'),
            ('ASSIGN', r'='), ('PLUS', r'\+'), ('MINUS', r'-'), ('MUL', r'\*'),
            ('DIV', r'/'), ('MOD', r'%'), ('POW', r'\^'), ('LPAREN', r'\('),
            ('RPAREN', r'\)'), ('SKIP', r'[ \t]+'), ('NEWLINE', r'\n'), ('MISMATCH', r'.'),
        ]
        self.regex = '|'.join(f'(?P<{n}>{p})' for n, p in self.patrones)

    def tokenizar(self, codigo):
        tokens = []
        for m in re.finditer(self.regex, codigo):
            t = m.lastgroup
            if t == 'SKIP':
                continue
            elif t == 'MISMATCH':
                raise Exception(f"Error Léxico: '{m.group(t)}'")
            tokens.append(Token(t, m.group(t), 1, m.start()))
        tokens.append(Token('EOF', '', 1, len(codigo)))
        return tokens


# --- 2. SINTÁCTICO (Nodos y Parser) ---
class NodoAST: pass


class Numero(NodoAST):
    def __init__(self, v): self.valor = float(v) if '.' in str(v) else int(v)

    def __repr__(self): return str(self.valor)


class Variable(NodoAST):
    def __init__(self, n): self.nombre = n

    def __repr__(self): return self.nombre


class OperacionBinaria(NodoAST):
    def __init__(self, i, o, d): self.izq, self.op, self.der = i, o, d

    def __repr__(self): return f"({self.izq} {self.op.valor} {self.der})"


class Asignacion(NodoAST):
    def __init__(self, v, e): self.variable, self.expresion = v, e

    def __repr__(self): return f"{self.variable} = {self.expresion}"


class LlamadaFuncion(NodoAST):
    def __init__(self, n, a): self.nombre, self.arg = n, a

    def __repr__(self): return f"{self.nombre}({self.arg})"


class AnalizadorSintactico:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        self.tok = self.tokens[self.pos]

    def consumir(self, tipo):
        if self.tok.tipo == tipo:
            v = self.tok
            self.pos += 1
            self.tok = self.tokens[self.pos]
            return v
        raise Exception(f"Sintáctico: Se esperaba {tipo}")

    def parse(self):
        if self.tok.tipo == 'ID' and self.pos + 1 < len(self.tokens) and self.tokens[self.pos + 1].tipo == 'ASSIGN':
            v = Variable(self.consumir('ID').valor)
            self.consumir('ASSIGN')
            return Asignacion(v, self.expresion())
        return self.expresion()

    def expresion(self):
        n = self.termino()
        while self.tok.tipo in ('PLUS', 'MINUS'):
            op = self.consumir(self.tok.tipo)
            n = OperacionBinaria(n, op, self.termino())
        return n

    def termino(self):
        n = self.factor()
        while self.tok.tipo in ('MUL', 'DIV', 'MOD'):
            op = self.consumir(self.tok.tipo)
            n = OperacionBinaria(n, op, self.factor())
        return n

    def factor(self):
        n = self.base()
        if self.tok.tipo == 'POW':
            op = self.consumir('POW')
            n = OperacionBinaria(n, op, self.factor())
        return n

    def base(self):
        t = self.tok
        if t.tipo == 'NUM': return Numero(self.consumir('NUM').valor)
        if t.tipo == 'ID': return Variable(self.consumir('ID').valor)
        if t.tipo == 'LPAREN':
            self.consumir('LPAREN')
            n = self.expresion()
            self.consumir('RPAREN')
            return n
        if t.tipo == 'SQRT':
            self.consumir('SQRT');
            self.consumir('LPAREN')
            n = self.expresion();
            self.consumir('RPAREN')
            return LlamadaFuncion("sqrt", n)
        raise Exception("Sintáctico: Token inesperado")


# --- 3. SEMÁNTICO, TAC Y OPTIMIZACIÓN ---
class AnalizadorSemantico:
    def __init__(self, memoria):
        self.memoria = memoria

    def visitar(self, n):
        if isinstance(n, Numero): return n.valor
        if isinstance(n, Variable):
            if n.nombre not in self.memoria: raise Exception(f"Variable '{n.nombre}' no definida")
            return self.memoria[n.nombre]
        if isinstance(n, Asignacion):
            val = self.visitar(n.expresion)
            self.memoria[n.variable.nombre] = val
            return val
        if isinstance(n, OperacionBinaria):
            i, d, op = self.visitar(n.izq), self.visitar(n.der), n.op.tipo
            if op == 'PLUS': return i + d
            if op == 'MINUS': return i - d
            if op == 'MUL': return i * d
            if op == 'DIV': return i / d
            if op == 'POW': return math.pow(i, d)
        if isinstance(n, LlamadaFuncion): return math.sqrt(self.visitar(n.arg))


class OptimizadorAST:
    def optimizar(self, n):
        if isinstance(n, OperacionBinaria):
            i, d = self.optimizar(n.izq), self.optimizar(n.der)
            if isinstance(i, Numero) and isinstance(d, Numero):
                # Propagación de constantes simple
                dummy = Token('NUM', '0', 0, 0)
                if n.op.tipo == 'PLUS': return Numero(i.valor + d.valor)
                if n.op.tipo == 'MUL': return Numero(i.valor * d.valor)
            return OperacionBinaria(i, n.op, d)
        if isinstance(n, Asignacion): return Asignacion(n.variable, self.optimizar(n.expresion))
        return n


class GeneradorTAC:
    def __init__(self):
        self.ops, self.count = [], 1

    def temp(self):
        t = f"t{self.count}";
        self.count += 1;
        return t

    def gen(self, n):
        if isinstance(n, Numero): return str(n.valor)
        if isinstance(n, Variable): return n.nombre
        if isinstance(n, OperacionBinaria):
            i, d, t = self.gen(n.izq), self.gen(n.der), self.temp()
            self.ops.append(f"{t} = {i} {n.op.valor} {d}")
            return t
        if isinstance(n, Asignacion):
            r = self.gen(n.expresion)
            self.ops.append(f"{n.variable.nombre} = {r}")
            return n.variable.nombre
        if isinstance(n, LlamadaFuncion):
            a, t = self.gen(n.arg), self.temp()
            self.ops.append(f"{t} = sqrt({a})")
            return t


def ejecutar_compilador():
    lexer = AnalizadorLexico()
    memoria = {"PI": 3.14159, "E": 2.71828}
    print("=== MathEval Compiler AD2026 ===")
    print("Escribe 'salir' para terminar.")

    while True:
        entrada = input("\nMathEval > ")
        if entrada.lower() == 'salir': break
        try:
            # 1. Léxico
            tokens = lexer.tokenizar(entrada)
            print(f"[LÉXICO] Tokens: {tokens}")

            # 2. Sintáctico
            parser = AnalizadorSintactico(tokens)
            ast = parser.parse()
            print(f"[SINTÁCTICO] AST: {ast}")

            # 3. Optimización
            opt = OptimizadorAST()
            ast_opt = opt.optimizar(ast)
            if str(ast) != str(ast_opt):
                print(f"[OPTIMIZACIÓN] AST Optimizado: {ast_opt}")

            # 4. TAC
            tac = GeneradorTAC()
            tac.gen(ast_opt)
            print("[CÓDIGO INTERMEDIO - TAC]:")
            for op in tac.ops: print(f"  {op}")

            # 5. Semántico / Ejecución
            sem = AnalizadorSemantico(memoria)
            res = sem.visitar(ast)
            print(f"[RESULTADO FINAL]: {res}")

        except Exception as e:
            print(f"!!! ERROR: {e}")


if __name__ == "__main__":
    ejecutar_compilador()