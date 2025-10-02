import random
import copy

# --------------------------
# 1) Utilidades: backtracking para generar solución completa
# --------------------------
def es_valido(tablero, fila, col, num):
    for c in range(9):
        if tablero[fila][c] == num:
            return False
    for r in range(9):
        if tablero[r][col] == num:
            return False
    br = (fila // 3) * 3
    bc = (col // 3) * 3
    for r in range(br, br + 3):
        for c in range(bc, bc + 3):
            if tablero[r][c] == num:
                return False
    return True

def generar_solucion_completa():
    tablero = [[0]*9 for _ in range(9)]
    numeros = list(range(1,10))
    def backtrack(pos=0):
        if pos == 81:
            return True
        r, c = divmod(pos, 9)
        if tablero[r][c] != 0:
            return backtrack(pos+1)
        random.shuffle(numeros)
        for n in numeros:
            if es_valido(tablero, r, c, n):
                tablero[r][c] = n
                if backtrack(pos+1):
                    return True
                tablero[r][c] = 0
        return False
    backtrack()
    return tablero

# --------------------------
# 2) Crear puzzle con 5 pistas
# --------------------------
def crear_puzzle_desde_solucion(solucion, num_pistas=5, seed=None):
    if seed is not None:
        random.seed(seed)
    puzzle = [[0]*9 for _ in range(9)]
    indices = list(range(81))
    random.shuffle(indices)
    for idx in indices[:num_pistas]:
        r, c = divmod(idx, 9)
        puzzle[r][c] = solucion[r][c]
    return puzzle

def obtener_posiciones_fijas(puzzle):
    fixed = [[False]*9 for _ in range(9)]
    for r in range(9):
        for c in range(9):
            if puzzle[r][c] != 0:
                fixed[r][c] = True
    return fixed

# --------------------------
# 3) Fitness y búsqueda local
# --------------------------
def fitness(individuo):
    conflictos = 0
    for c in range(9):
        col = [individuo[r][c] for r in range(9)]
        conflictos += (9 - len(set(col)))
    for br in range(0,9,3):
        for bc in range(0,9,3):
            block = []
            for r in range(br, br+3):
                for c in range(bc, bc+3):
                    block.append(individuo[r][c])
            conflictos += (9 - len(set(block)))
    return conflictos

def hill_climb(individuo, fixed, max_iter=50):
    mejor = copy.deepcopy(individuo)
    mejor_fit = fitness(mejor)
    for _ in range(max_iter):
        r = random.randint(0, 8)
        no_fijos = [c for c in range(9) if not fixed[r][c]]
        if len(no_fijos) >= 2:
            a, b = random.sample(no_fijos, 2)
            nuevo = copy.deepcopy(mejor)
            nuevo[r][a], nuevo[r][b] = nuevo[r][b], nuevo[r][a]
            f = fitness(nuevo)
            if f < mejor_fit:
                mejor, mejor_fit = nuevo, f
    return mejor

# --------------------------
# 4) Operadores genéticos
# --------------------------
def seleccion_por_torneo(poblacion, puntuaciones, k=3):
    idxs = random.sample(range(len(poblacion)), k)
    mejor = min(idxs, key=lambda i: puntuaciones[i])
    return copy.deepcopy(poblacion[mejor])

def cruce_por_filas(parent1, parent2, fixed, tasa_cruce=0.9):
    hijo = copy.deepcopy(parent1)
    if random.random() >= tasa_cruce:
        return hijo
    for r in range(9):
        if random.random() < 0.5:
            fila2 = parent2[r]
            new_row = [parent1[r][c] if fixed[r][c] else fila2[c] for c in range(9)]
            hijo[r] = new_row
    return hijo

def mutar_por_swap(individuo, fixed, tasa_mutacion=0.2):
    hijo = copy.deepcopy(individuo)
    for r in range(9):
        if random.random() < tasa_mutacion:
            no_fijos = [c for c in range(9) if not fixed[r][c]]
            if len(no_fijos) >= 2:
                a, b = random.sample(no_fijos, 2)
                hijo[r][a], hijo[r][b] = hijo[r][b], hijo[r][a]
    return hijo

# --------------------------
# 5) Algoritmo genético Sudoku
# --------------------------
def algoritmo_genetico_sudoku(puzzle, fixed,
                              tamano_poblacion=1000,
                              generaciones=20000,
                              tasa_cruce=0.9,
                              tasa_mutacion_inicial=0.1,
                              tamano_elitismo=50,
                              torneo_k=3):
    # Inicializar población
    def crear_individuo():
        individuo = [row[:] for row in puzzle]
        for r in range(9):
            present = set(val for val in puzzle[r] if val != 0)
            missing = [n for n in range(1,10) if n not in present]
            random.shuffle(missing)
            it = iter(missing)
            for c in range(9):
                if not fixed[r][c]:
                    individuo[r][c] = next(it)
        return individuo

    poblacion = [crear_individuo() for _ in range(tamano_poblacion)]
    mejor_global = None
    mejor_fit_global = float('inf')

    tasa_mutacion = tasa_mutacion_inicial
    sin_mejora = 0

    for gen in range(generaciones):
        puntuaciones = [fitness(ind) for ind in poblacion]
        orden = sorted(range(len(poblacion)), key=lambda i: puntuaciones[i])
        poblacion = [poblacion[i] for i in orden]
        puntuaciones = [puntuaciones[i] for i in orden]

        # elitismo
        nueva = [copy.deepcopy(ind) for ind in poblacion[:tamano_elitismo]]

        while len(nueva) < tamano_poblacion:
            padre1 = seleccion_por_torneo(poblacion, puntuaciones, k=torneo_k)
            padre2 = seleccion_por_torneo(poblacion, puntuaciones, k=torneo_k)
            hijo = cruce_por_filas(padre1, padre2, fixed, tasa_cruce=tasa_cruce)
            hijo = mutar_por_swap(hijo, fixed, tasa_mutacion=tasa_mutacion)
            nueva.append(hijo)

        # búsqueda local al mejor
        mejor_candidato = hill_climb(nueva[0], fixed)
        nueva[0] = mejor_candidato

        poblacion = nueva
        puntuaciones = [fitness(ind) for ind in poblacion]

        mejor_fit = min(puntuaciones)
        mejor_ind = poblacion[puntuaciones.index(mejor_fit)]

        if mejor_fit < mejor_fit_global:
            mejor_fit_global = mejor_fit
            mejor_global = copy.deepcopy(mejor_ind)
            sin_mejora = 0
        else:
            sin_mejora += 1

        # mutación adaptativa
        if sin_mejora > 200:
            tasa_mutacion = min(0.5, tasa_mutacion + 0.05)
            sin_mejora = 0

        print(f"Gen {gen} -> Mejor fitness: {mejor_fit}")

        if mejor_fit == 0:
            print("✅ Solución encontrada en la generación", gen)
            break

    return mejor_global, mejor_fit_global

# --------------------------
# 6) Impresión
# --------------------------
def imprimir_tablero(tablero):
    for r in range(9):
        if r % 3 == 0 and r != 0:
            print("-"*21)
        row = ""
        for c in range(9):
            if c % 3 == 0 and c != 0:
                row += "| "
            val = tablero[r][c]
            row += (str(val) if val != 0 else ".") + " "
        print(row)

# --------------------------
# 7) Main
# --------------------------
if __name__ == "__main__":
    random.seed()
    solucion = generar_solucion_completa()
    puzzle = crear_puzzle_desde_solucion(solucion, num_pistas=5)
    fixed = obtener_posiciones_fijas(puzzle)

    print("Sudoku inicial con 5 valores:")
    imprimir_tablero(puzzle)

    mejor, fit = algoritmo_genetico_sudoku(
        puzzle, fixed,
        tamano_poblacion=1000,
        generaciones=1000,
        tasa_cruce=0.9,
        tasa_mutacion_inicial=0.1,
        tamano_elitismo=50
    )

    print("\nMejor solución encontrada (fitness =", fit, "):")
    imprimir_tablero(mejor)
