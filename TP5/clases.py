# clases.py
import random
import config

# --- Clases de Objetos del Sistema ---

class Ayudante:
    def __init__(self):
        self.nombre = "Ayudante"
        self.estado = "libre"  # libre | ocupado
        self.tarea_actual = None # <-- ¡CLAVE! Para saber qué está haciendo

class Relojero:
    def __init__(self):
        self.nombre = "Relojero"
        # ER, RR, TR, libre (según tu definición)
        self.estado = "libre"

# --- Clases para manejar el Vector de Estado y Estadísticas ---

class FilaVectorEstado:
    """ Una clase para almacenar limpiamente los datos de UNA fila """
    def __init__(self, iteracion, reloj, evento):
        self.iteracion = iteracion
        self.reloj = reloj
        self.evento = evento

        # Próximos eventos (la "agenda")
        self.proxima_llegada = 0.0
        self.fin_atencion_ayudante = float('inf')
        self.fin_reparacion = float('inf')
        self.fin_refrigerio = float('inf')

        # Variables Aleatorias (RNDs)
        self.rnd_llegada = None
        self.rnd_tipo_atencion = None
        self.rnd_tiempo_atencion = None
        self.rnd_refrigerio = None
        self.rnd_cafe = None # El RND de la EDO
        self.rnd_tiempo_reparacion = None

        # Variables de Estado (Colas y Servidores)
        self.tipo_atencion_llegada = "" # Qué quiere el cliente que llega
        self.estado_ayudante = "libre"
        self.tarea_ayudante = None # <-- ¡CLAVE! Guardamos la tarea actual
        self.estado_relojero = "libre"
        self.cola_ayudante = 0  # Cola FCFS general
        self.cola_reparar = 0   # Cola del relojero (ER)
        self.cola_retirar_reparado = config.RELOJES_INICIALES_RETIRAR
        
        # Estadísticas
        self.total_cafecitos = 0
        self.tiempo_ocupado_ayudante = 0.0
        self.tiempo_ocupado_relojero = 0.0
        self.total_clientes_retirar = 0
        self.total_retirar_sin_stock = 0
        
    def __repr__(self):
        # Representación simple para imprimir en consola
        return (f"[{self.iteracion}] Reloj: {self.reloj:.2f} | Evento: {self.evento} | "
                f"Ayudante: {self.estado_ayudante} ({self.tarea_ayudante}) | Relojero: {self.estado_relojero} | "
                f"Cola Ayudante: {self.cola_ayudante} | Cola Reparar: {self.cola_reparar}")

class Simulacion:
    """
    El motor principal. Contiene la lógica del bucle, el reloj,
    y el vector de estado completo.
    """
    def __init__(self):
        self.reloj = 0.0
        self.vector_de_estado = []
        self.integraciones_edo = [] # Lista para guardar las tablas de EDO
        
        # Servidores
        self.ayudante = Ayudante()
        self.relojero = Relojero()

        # Variables de estado y estadísticas
        self.cola_ayudante = 0
        self.cola_reparar = 0
        self.cola_retirar_reparado = config.RELOJES_INICIALES_RETIRAR
        self.total_cafecitos = 0
        self.tiempo_acum_ocupado_ayudante = 0.0
        self.tiempo_acum_ocupado_relojero = 0.0
        self.total_clientes_retirar = 0
        self.total_retirar_sin_stock = 0
        
        # --- Agenda de Eventos (Tiempos de Fin) ---
        self.tiempo_proxima_llegada = 0.0
        self.tiempo_fin_atencion_ayudante = float('inf')
        self.tiempo_fin_reparacion = float('inf')
        self.tiempo_fin_refrigerio = float('inf')

        # --- Fila Cero ---
        self.reloj = 0.0
        
        calc_llegada_inicial = self.calcular_tiempo_llegada()
        self.tiempo_proxima_llegada = calc_llegada_inicial["tiempo"]
        
        fila_cero = self.guardar_fila_vector_estado(0, "Inicio")
        fila_cero.rnd_llegada = calc_llegada_inicial["rnd"]

    def get_proximo_evento(self):
        """ Encuentra el evento más próximo en la agenda """
        tiempos = {
            "llegada_cliente": self.tiempo_proxima_llegada,
            "fin_atencion_ayudante": self.tiempo_fin_atencion_ayudante,
            "fin_reparacion": self.tiempo_fin_reparacion,
            "fin_refrigerio": self.tiempo_fin_refrigerio
        }
        
        evento = min(tiempos, key=tiempos.get)
        proximo_reloj = tiempos[evento]
        
        return evento, proximo_reloj

    def guardar_fila_vector_estado(self, iteracion, evento):
        """
        Crea un "snapshot" (foto) del sistema y lo guarda.
        """
        fila = FilaVectorEstado(iteracion, self.reloj, evento)
        
        fila.proxima_llegada = self.tiempo_proxima_llegada
        fila.fin_atencion_ayudante = self.tiempo_fin_atencion_ayudante
        fila.fin_reparacion = self.tiempo_fin_reparacion
        fila.fin_refrigerio = self.tiempo_fin_refrigerio

        fila.estado_ayudante = self.ayudante.estado
        fila.tarea_ayudante = self.ayudante.tarea_actual # <-- ¡CLAVE! Guardamos la tarea
        fila.estado_relojero = self.relojero.estado
        fila.cola_ayudante = self.cola_ayudante
        fila.cola_reparar = self.cola_reparar
        fila.cola_retirar_reparado = self.cola_retirar_reparado
        
        fila.total_cafecitos = self.total_cafecitos
        fila.tiempo_ocupado_ayudante = self.tiempo_acum_ocupado_ayudante
        fila.tiempo_ocupado_relojero = self.tiempo_acum_ocupado_relojero
        fila.total_clientes_retirar = self.total_clientes_retirar
        fila.total_retirar_sin_stock = self.total_retirar_sin_stock
        
        self.vector_de_estado.append(fila)
        return fila

    # --- Funciones de Cálculo de Tiempo (con RNDs) ---
    
    def calcular_tiempo_llegada(self):
        rnd = random.random()
        tiempo = config.LLEGADA_MIN + rnd * (config.LLEGADA_MAX - config.LLEGADA_MIN)
        return {"tiempo": tiempo, "rnd": rnd}

    def calcular_tiempo_atencion_compra(self):
        rnd = random.random()
        tiempo = config.COMPRA_MIN + rnd * (config.COMPRA_MAX - config.COMPRA_MIN)
        return {"tiempo": tiempo, "rnd": rnd}

    def calcular_tiempo_reparacion(self):
        rnd = random.random()
        tiempo = config.REPARACION_MIN + rnd * (config.REPARACION_MAX - config.REPARACION_MIN)
        return {"tiempo": tiempo, "rnd": rnd}