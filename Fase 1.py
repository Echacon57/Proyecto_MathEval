import re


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


# --- Pruebas de funcionamiento ---
if __name__ == '__main__':
    lexer = AnalizadorLexico()

    print("--- PRUEBA 1: Entrada Válida ---")
    codigo_valido = "area = 3.1416 * (radio ^ 2)\n sqrt(16) + 4"
    print(f"Código fuente:\n{codigo_valido}\n")

    try:
        tokens = lexer.tokenizar(codigo_valido)
        for t in tokens:
            print(t)
    except RuntimeError as e:
        print(e)

    print("\n--- PRUEBA 2: Error Léxico ---")
    # El símbolo '@' o '$' no pertenece al lenguaje
    codigo_invalido = "precio = 100 $\n total = precio * 2"
    print(f"Código fuente:\n{codigo_invalido}\n")

    try:
        lexer.tokenizar(codigo_invalido)
    except RuntimeError as e:
        print(e)  # Esto atrapará el error y mostrará la línea y columna exactas