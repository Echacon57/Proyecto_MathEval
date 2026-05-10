import re
import math


class Token:
    """Clase para representar cada componente léxico encontrado."""

    def __init__(self, tipo, valor, linea, columna):
        self.tipo = tipo
        self.valor = valor
        self.linea = linea
        self.columna = columna

    def __repr__(self):
        return f"Token({self.tipo}, '{self.valor}', Linea: {self.linea}, Col: {self.columna})"


class AnalizadorLexico:
    def __init__(self):
        # Definición de tokens, lexemas y patrones usando expresiones regulares
        # El orden es MUY importante. Las palabras reservadas (como sqrt) van antes que los ID.
        self.patrones = [
            ('NUM', r'\d+(\.\d+)?'),  # Números enteros o decimales
            ('SQRT', r'sqrt\b'),  # Palabra reservada para raíz (con límite de palabra \b)
            ('ID', r'[A-Za-z_][A-Za-z0-9_]*'),  # Identificadores (variables)
            ('ASSIGN', r'='),  # Asignación
            ('PLUS', r'\+'),  # Suma
            ('MINUS', r'-'),  # Resta
            ('MUL', r'\*'),  # Multiplicación
            ('DIV', r'/'),  # División
            ('MOD', r'%'),  # Módulo
            ('POW', r'\^'),  # Potencia
            ('LPAREN', r'\('),  # Paréntesis izquierdo
            ('RPAREN', r'\)'),  # Paréntesis derecho
            ('SKIP', r'[ \t]+'),  # Espacios y tabulaciones (ignorar)
            ('NEWLINE', r'\n'),  # Saltos de línea
            ('MISMATCH', r'.'),  # Cualquier otro caracter (Para errores léxicos)
        ]
        # Unimos todos los patrones en una sola expresión regular usando grupos con nombre
        self.regex = '|'.join(f'(?P<{nombre}>{patron})' for nombre, patron in self.patrones)

    def tokenizar(self, codigo):
        """Genera una lista de tokens a partir del código fuente."""
        tokens = []
        numero_linea = 1
        inicio_linea = 0

        # re.finditer busca todas las coincidencias en el texto
        for match in re.finditer(self.regex, codigo):
            tipo = match.lastgroup
            valor = match.group(tipo)
            columna = match.start() - inicio_linea

            if tipo == 'SKIP':
                continue  # Ignoramos espacios en blanco
            elif tipo == 'NEWLINE':
                inicio_linea = match.end()
                numero_linea += 1
                continue
            elif tipo == 'MISMATCH':
                # Manejo de errores léxicos
                raise RuntimeError(
                    f"Error Léxico: Caracter inesperado '{valor}' en la línea {numero_linea}, columna {columna}")

            # Agregamos el token válido a la lista
            tokens.append(Token(tipo, valor, numero_linea, columna))

        # Añadimos un token especial de Fin de Archivo (EOF)
        tokens.append(Token('EOF', '', numero_linea, len(codigo) - inicio_linea))
        return tokens


#Árbol de sintaxis abstracta:
class NodoAST:
    pass

class Numero(NodoAST):
    def __init__(self, token):
        self.token = token
        self.valor = float(token.valor) if '.' in token.valor else int(token.valor)
    def __repr__(self): return f"{self.valor}"

class Variable(NodoAST):
    def __init__(self, token):
        self.nombre = token.valor
    def __repr__(self): return f"{self.nombre}"

class OperacionBinaria(NodoAST):
    def __init__(self, izq, operador, der):
        self.izq = izq
        self.operador = operador  # Token del operador (+, -, *, etc.)
        self.der = der
    def __repr__(self): return f"({self.izq} {self.operador.valor} {self.der})"

class Asignacion(NodoAST):
    def __init__(self, variable, expresion):
        self.variable = variable
        self.expresion = expresion
    def __repr__(self): return f"Asignar({self.variable.nombre} = {self.expresion})"

class LlamadaFuncion(NodoAST):
    def __init__(self, nombre_funcion, argumento):
        self.nombre_funcion = nombre_funcion
        self.argumento = argumento
    def __repr__(self): return f"{self.nombre_funcion}({self.argumento})"

#Parser Analizador Sintáctico
class AnalizadorSintactico:
    def __init__(self, tokens):
        self.tokens = tokens
        self.posActual = 0
        self.tokenActual = self.tokens[self.posActual]

    def error(self, mensaje):
        # Manejo de errores sintácticos
        raise Exception(
            f"Error Sintáctico: {mensaje} en línea {self.tokenActual.linea}, col {self.tokenActual.columna}")

    def avanzar(self):
        self.posActual += 1
        if self.posActual < len(self.tokens):
            self.tokenActual = self.tokens[self.posActual]

    def consumir(self, tipo_esperado):
        """Verifica que el token actual sea el esperado y avanza."""
        if self.tokenActual.tipo == tipo_esperado:
            self.avanzar()
        else:
            self.error(f"Se esperaba {tipo_esperado}, pero se encontró {self.tokenActual.tipo}")

    # --- Reglas de la Gramática ---

    def parse_instruccion(self):
        # <Instruccion> ::= <ID> "=" <Expresion> | <Expresion>
        if self.tokenActual.tipo == 'ID':
            # Vemos si el siguiente token es un '=' para saber si es asignación
            if self.posActual + 1 < len(self.tokens) and self.tokens[self.posActual + 1].tipo == 'ASSIGN':
                var_nodo = Variable(self.tokenActual)
                self.consumir('ID')
                self.consumir('ASSIGN')
                expr_nodo = self.parse_expresion()
                return Asignacion(var_nodo, expr_nodo)

        return self.parse_expresion()

    def parse_expresion(self):
        # <Expresion> ::= <Termino> ( ("+" | "-") <Termino> )*
        nodo = self.parse_termino()
        while self.tokenActual.tipo in ('PLUS', 'MINUS'):
            operador = self.tokenActual
            self.consumir(self.tokenActual.tipo)
            nodo = OperacionBinaria(nodo, operador, self.parse_termino())
        return nodo

    def parse_termino(self):
        # <Termino> ::= <Factor> ( ("*" | "/" | "%") <Factor> )*
        nodo = self.parse_factor()
        while self.tokenActual.tipo in ('MUL', 'DIV', 'MOD'):
            operador = self.tokenActual
            self.consumir(self.tokenActual.tipo)
            nodo = OperacionBinaria(nodo, operador, self.parse_factor())
        return nodo

    def parse_factor(self):
        # <Factor> ::= <Base> ( "^" <Factor> )* (Recursivo por la derecha para potencias)
        nodo = self.parse_base()
        if self.tokenActual.tipo == 'POW':
            operador = self.tokenActual
            self.consumir('POW')
            nodo = OperacionBinaria(nodo, operador, self.parse_factor())
        return nodo

    def parse_base(self):
        # <Base> ::= "(" <Expresion> ")" | "sqrt(" <Expresion> ")" | <NUM> | <ID>
        token = self.tokenActual

        if token.tipo == 'NUM':
            self.consumir('NUM')
            return Numero(token)

        elif token.tipo == 'ID':
            self.consumir('ID')
            return Variable(token)

        elif token.tipo == 'LPAREN':
            self.consumir('LPAREN')
            nodo = self.parse_expresion()
            self.consumir('RPAREN')
            return nodo

        elif token.tipo == 'SQRT':
            self.consumir('SQRT')
            self.consumir('LPAREN')
            nodo = self.parse_expresion()
            self.consumir('RPAREN')
            return LlamadaFuncion("sqrt", nodo)

        elif token.tipo == 'MINUS':  # Soporte para números negativos (ej. -5)
            self.consumir('MINUS')
            nodo = self.parse_base()
            # Lo representamos multiplicando por -1 en el AST
            return OperacionBinaria(Numero(Token('NUM', '-1', token.linea, token.columna)), token, nodo)

        self.error("Token inesperado")

    def parse(self):
        """Inicia el análisis sintáctico y genera el AST."""
        return self.parse_instruccion()


class TablaSimbolos:
    def __init__(self):
        # Diccionario para almacenar nuestras variables
        self.simbolos = {}
        # Toque "Pro": Precargamos constantes matemáticas universales
        self.simbolos['PI'] = 3.14159265359
        self.simbolos['E'] = 2.71828182846

    def definir(self, nombre, valor):
        """Guarda o actualiza una variable en la memoria."""
        self.simbolos[nombre] = valor

    def obtener(self, nombre):
        """Recupera el valor de una variable. Si no existe, lanza un Error Semántico."""
        if nombre not in self.simbolos:
            raise Exception(f"Error Semántico: La variable '{nombre}' no ha sido definida.")
        return self.simbolos[nombre]


class AnalizadorSemantico:
    def __init__(self, ast):
        self.ast = ast
        self.tabla = TablaSimbolos()

    def evaluar(self):
        """Inicia el recorrido del AST para evaluarlo semánticamente."""
        return self.visitar(self.ast)

    def visitar(self, nodo):
        """Despachador dinámico: llama al método correcto según el tipo de Nodo."""
        # Esto buscará un método llamado, por ejemplo, 'visitar_Numero' o 'visitar_Asignacion'
        metodo = f'visitar_{type(nodo).__name__}'
        visitante = getattr(self, metodo, self.error_generico)
        return visitante(nodo)

    def error_generico(self, nodo):
        raise Exception(f"No se encontró un método para evaluar el nodo {type(nodo).__name__}")

    # --- Métodos de Evaluación por tipo de Nodo ---

    def visitar_Numero(self, nodo):
        return nodo.valor

    def visitar_Variable(self, nodo):
        # Validación Semántica: Revisamos la tabla de símbolos
        return self.tabla.obtener(nodo.nombre)

    def visitar_Asignacion(self, nodo):
        # Primero se evalua toda la expresión matemática de la derecha
        valor = self.visitar(nodo.expresion)
        # Luego se guarda en la tabla de símbolos usando el nombre de la variable izquierda
        self.tabla.definir(nodo.variable.nombre, valor)
        return valor

    def visitar_OperacionBinaria(self, nodo):
        izq = self.visitar(nodo.izq)
        der = self.visitar(nodo.der)
        operador = nodo.operador.tipo

        if operador == 'PLUS':
            return izq + der
        elif operador == 'MINUS':
            return izq - der
        elif operador == 'MUL':
            return izq * der
        elif operador == 'DIV':
            if der == 0:
                raise Exception("Error Matemático (Semántico): División por cero.")
            return izq / der
        elif operador == 'MOD':
            return izq % der
        elif operador == 'POW':
            return math.pow(izq, der)
        return None

    def visitar_LlamadaFuncion(self, nodo):
        argumento = self.visitar(nodo.argumento)

        if nodo.nombre_funcion == "sqrt":
            if argumento < 0:
                raise Exception("Error Matemático (Semántico): Raíz cuadrada de un número negativo.")
            return math.sqrt(argumento)
        return None


class GeneradorTAC:
    def __init__(self, ast):
        self.ast = ast
        self.codigo_generado = []
        self.contador_temporales = 1

    def generar(self):
        """Inicia el recorrido del AST para generar el código intermedio."""
        self.codigo_generado = []
        self.contador_temporales = 1
        self.visitar(self.ast)
        return self.codigo_generado

    def nuevo_temporal(self):
        """Crea el nombre para una nueva variable temporal (ej. t1, t2, t3)."""
        nombre = f"t{self.contador_temporales}"
        self.contador_temporales += 1
        return nombre

    def visitar(self, nodo):
        metodo = f'visitar_{type(nodo).__name__}'
        visitante = getattr(self, metodo, self.error_generico)
        return visitante(nodo)

    def error_generico(self, nodo):
        raise Exception(f"TAC: No se encontró método para {type(nodo).__name__}")

    # --- Reglas de Generación por Nodo ---

    def visitar_Numero(self, nodo):
        # Los números se devuelven tal cual como texto
        return str(nodo.valor)

    def visitar_Variable(self, nodo):
        # Las variables se devuelven por su nombre
        return nodo.nombre

    def visitar_OperacionBinaria(self, nodo):
        # Primero procesamos las ramas izquierda y derecha
        izq = self.visitar(nodo.izq)
        der = self.visitar(nodo.der)

        # Obtenemos el operador (+, -, *, etc.)
        operador = nodo.operador.valor

        # Creamos una variable temporal para guardar el resultado de esta operación
        temp = self.nuevo_temporal()

        # Guardamos la instrucción TAC
        instruccion = f"{temp} = {izq} {operador} {der}"
        self.codigo_generado.append(instruccion)

        return temp

    def visitar_LlamadaFuncion(self, nodo):
        argumento = self.visitar(nodo.argumento)
        temp = self.nuevo_temporal()

        # TAC para llamada a función
        instruccion = f"{temp} = {nodo.nombre_funcion}({argumento})"
        self.codigo_generado.append(instruccion)

        return temp

    def visitar_Asignacion(self, nodo):
        # Procesamos la expresión de la derecha
        resultado_expr = self.visitar(nodo.expresion)

        # Asignamos el resultado final a la variable real del usuario
        instruccion = f"{nodo.variable.nombre} = {resultado_expr}"
        self.codigo_generado.append(instruccion)

        return nodo.variable.nombre


class OptimizadorAST:
    def optimizar(self, nodo):
        """Inicia el recorrido del AST para simplificar constantes."""
        metodo = f'visitar_{type(nodo).__name__}'
        visitante = getattr(self, metodo, self.error_generico)
        return visitante(nodo)

    def error_generico(self, nodo):
        return nodo

    def visitar_Numero(self, nodo):
        # Un número ya es una constante mínima
        return nodo

    def visitar_Variable(self, nodo):
        # Las variables no se pueden optimizar en esta fase porque su valor
        # depende de la memoria (Tabla de Símbolos) en tiempo de ejecución.
        return nodo

    def visitar_OperacionBinaria(self, nodo):
        # Optimizamos recursivamente la rama izquierda y derecha
        izq_opt = self.optimizar(nodo.izq)
        der_opt = self.optimizar(nodo.der)

        # PROPAGACIÓN DE CONSTANTES
        # Si ambas ramas resultaron ser números puros, las resolvemos aquí mismo.
        if isinstance(izq_opt, Numero) and isinstance(der_opt, Numero):
            val_izq = izq_opt.valor
            val_der = der_opt.valor
            operador = nodo.operador.tipo

            try:
                resultado = 0
                if operador == 'PLUS':
                    resultado = val_izq + val_der
                elif operador == 'MINUS':
                    resultado = val_izq - val_der
                elif operador == 'MUL':
                    resultado = val_izq * val_der
                elif operador == 'DIV':
                    resultado = val_izq / val_der
                elif operador == 'MOD':
                    resultado = val_izq % val_der
                elif operador == 'POW':
                    resultado = math.pow(val_izq, val_der)

                # Creamos un "Token falso" para inyectar el resultado como un nuevo Nodo
                token_dummy = Token('NUM', str(resultado), 0, 0)
                return Numero(token_dummy)
            except Exception:
                pass  # Si hay división por cero, lo dejamos pasar para que falle en el analizador semántico

        # Si no se pudo optimizar (porque hay una variable de por medio),
        # devolvemos el nodo original pero con sus hijos optimizados
        return OperacionBinaria(izq_opt, nodo.operador, der_opt)

    def visitar_LlamadaFuncion(self, nodo):
        arg_opt = self.optimizar(nodo.argumento)

        if isinstance(arg_opt, Numero):
            if nodo.nombre_funcion == "sqrt" and arg_opt.valor >= 0:
                resultado = math.sqrt(arg_opt.valor)
                token_dummy = Token('NUM', str(resultado), 0, 0)
                return Numero(token_dummy)

        return LlamadaFuncion(nodo.nombre_funcion, arg_opt)

    def visitar_Asignacion(self, nodo):
        expr_opt = self.optimizar(nodo.expresion)
        return Asignacion(nodo.variable, expr_opt)

if __name__ == '__main__':
    lexer = AnalizadorLexico()
    # Inicializamos un evaluador principal vacío.
    # Este objeto conservará su Tabla de Símbolos durante todas las pruebas válidas.
    evaluador_principal = AnalizadorSemantico(None)

    print("==================================================")
    print("--- PRUEBAS ---  ")
    # PRUEBA 1: Asignación y Memoria
    print("--- PRUEBA 1 ---")
    codigo_valido_1 = "radio = 5"
    print(f"Ejecutando: {codigo_valido_1}")
    tokens1 = lexer.tokenizar(codigo_valido_1)
    parser1 = AnalizadorSintactico(tokens1)
    evaluador_principal.ast = parser1.parse()
    evaluador_principal.evaluar()

    codigo_valido_2 = "area = PI * (radio ^ 2)"
    print(f"Ejecutando: {codigo_valido_2}")
    tokens2 = lexer.tokenizar(codigo_valido_2)
    parser2 = AnalizadorSintactico(tokens2)
    evaluador_principal.ast = parser2.parse()
    resultado_area = evaluador_principal.evaluar()
    print(f"Resultado del Área: {resultado_area:.4f}\n")

    # PRUEBA 2: Manejo de Errores Semánticos
    print("--- PRUEBA 2 ---")
    codigo_error = "total = subtotal + 10"
    print(f"Ejecutando: {codigo_error}")
    try:
        tokens_err = lexer.tokenizar(codigo_error)
        parser_err = AnalizadorSintactico(tokens_err)
        # Usamos un evaluador temporal para atrapar el error sin ensuciar la memoria principal
        evaluador_err = AnalizadorSemantico(parser_err.parse())
        evaluador_err.evaluar()
    except Exception as e:
        print(f">> EXCEPCIÓN ATRAPADA: {e}\n")

    # --- PRUEBA 3: Múltiples líneas en lista --
    print("--- PRUEBA 3 ---")
    script_financiero = [
        "prestamo = 150000",
        "tasa_anual = 0.12",
        "tasa_mensual = tasa_anual / 12",
        "meses = 24",
        "factor = (1 + tasa_mensual) ^ meses",
        "cuota = (prestamo * tasa_mensual * factor) / (factor - 1)"
    ]

    for linea in script_financiero:
        print(f"Ejecutando: {linea}")
        tokens = lexer.tokenizar(linea)
        parser = AnalizadorSintactico(tokens)
        evaluador_principal.ast = parser.parse()
        evaluador_principal.evaluar()

    print(f">> Resultado final de la cuota mensual: {evaluador_principal.tabla.obtener('cuota'):.2f}\n")

    # --- PRUEBA 4: Múltiples operaciones en una línea ---
    print("--- PRUEBA 4 ---")
    codigo_distancia = "distancia = sqrt((10 - 4)^2 + (12 - 4)^2)"
    print(f"Ejecutando: {codigo_distancia}")
    tokens_dist = lexer.tokenizar(codigo_distancia)
    parser_dist = AnalizadorSintactico(tokens_dist)
    evaluador_principal.ast = parser_dist.parse()
    evaluador_principal.evaluar()
    print(f">> Distancia calculada: {evaluador_principal.tabla.obtener('distancia'):.2f}\n")

    # --- REPORTE FINAL DE MEMORIA ---
    print("\n=====ESTADO FINAL DE LA MEMORIA (SÍMBOLOS)=====")
    for var, val in evaluador_principal.tabla.simbolos.items():
        if var not in ['PI', 'E']:  # Filtramos las constantes nativas para una vista más limpia
            # Formateamos la salida dependiendo si es flotante o entero
            if isinstance(val, float):
                print(f"  {var} = {val:.4f}")
            else:
                print(f"  {var} = {val}")

    print("\n=====CÓDIGO INTERMEDIO Y OPTIMIZACIÓN (TAC)=====")
    codigo_tac = "resultado = (10 + 5) * sqrt(16) - (radio ^ 2)"
    print(f"Código fuente: {codigo_tac}\n")

    # 1. Análisis Léxico y Sintáctico
    tokens_tac = lexer.tokenizar(codigo_tac)
    parser_tac = AnalizadorSintactico(tokens_tac)
    ast_original = parser_tac.parse()

    # 2. TAC Sin Optimizar
    generador_normal = GeneradorTAC(ast_original)
    inst_normales = generador_normal.generar()

    print("--- TAC NORMAL (Sin Optimizar) ---")
    for i, inst in enumerate(inst_normales):
        print(f"  {i + 1:02d} | {inst}")

    # 3. Aplicamos el Optimizador al AST
    optimizador = OptimizadorAST()
    ast_optimizado = optimizador.optimizar(ast_original)

    # 4. Generamos TAC con el AST Optimizado
    generador_opt = GeneradorTAC(ast_optimizado)
    inst_optimizadas = generador_opt.generar()

    print("\n--- TAC OPTIMIZADO (Propagación de Constantes) ---")
    for i, inst in enumerate(inst_optimizadas):
        print(f"  {i + 1:02d} | {inst}")