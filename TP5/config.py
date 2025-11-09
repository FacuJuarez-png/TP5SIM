# config.py
# --- Parámetros de Simulación ---
TIEMPO_SIMULACION_DIAS = 30  # Usado para calcular el promedio de cafés
HORAS_POR_DIA = 8

# --- Parámetros de Llegada (U[13, 17]) ---
LLEGADA_MIN = 13.0
LLEGADA_MAX = 17.0

# --- Parámetros del Ayudante ---
# Tiempos de atención
COMPRA_MIN = 6.0
COMPRA_MAX = 10.0
ATENCION_SIMPLE = 3.0  # Para entregar o retirar

# Probabilidades de tipo de atención
PROB_COMPRAR = 0.45
PROB_ENTREGAR = 0.25
PROB_RETIRAR = 0.30  # (1.0 - 0.45 - 0.25)

# --- Parámetros del Relojero ---
REPARACION_MIN = 18.0
REPARACION_MAX = 22.0
PROB_REFRIGERIO = 0.1

# --- Parámetros de la EDO (Refrigerio) ---
H_INTEGRACION = 1.0  # El paso 'h' parametrizable. (1.0 = 1 minuto)
CONSTANTE_A = 0.1    # "a es una constante"
PROB_CAFE = 0.5       # "igual probabilidad"
C_CAFE = 80.0
C_REFRESCO = 50.0

# --- Condiciones Iniciales ---
RELOJES_INICIALES_RETIRAR = 3