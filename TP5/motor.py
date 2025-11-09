# motor.py
import random
import config
import utils
from clases import Simulacion

# --- ¡CLAVE! ---
# La cola del ayudante ahora es una lista (queue) de TAREAS, no un número
g_cola_ayudante_tareas = []

def ejecutar_simulacion(max_tiempo, max_iteraciones, h_integracion):
    """
    Función principal que corre el motor de simulación.
    """
    
    # Limpiar la cola global al iniciar una nueva simulación
    global g_cola_ayudante_tareas
    g_cola_ayudante_tareas = []
    
    sim = Simulacion()
    iteracion = 1

    # Bucle principal: se detiene por tiempo O por iteraciones
    # (El 'or 1' es por si el usuario pone N=0, para evitar un bucle infinito)
    while (sim.reloj <= max_tiempo or max_tiempo == 0) and (iteracion <= max_iteraciones or max_iteraciones == 0):
        
        evento_actual, proximo_reloj = sim.get_proximo_evento()
        
        # --- AVANZAR RELOJ ---
        tiempo_delta = proximo_reloj - sim.reloj
        if sim.ayudante.estado == "ocupado":
            sim.tiempo_acum_ocupado_ayudante += tiempo_delta
        if sim.relojero.estado != "libre":
            sim.tiempo_acum_ocupado_relojero += tiempo_delta
            
        sim.reloj = proximo_reloj
        
        # --- PROCESAR EVENTO ---
        
        if evento_actual == "llegada_cliente":
            
            calc_llegada = sim.calcular_tiempo_llegada()
            sim.tiempo_proxima_llegada = sim.reloj + calc_llegada["tiempo"]
            
            # --- Lógica de Tipo Atención (CDF) ---
            rnd_tipo_atencion = random.random()
            if rnd_tipo_atencion <= config.PROB_COMPRAR: # 0.45
                tipo_atencion = "comprar"
            elif rnd_tipo_atencion <= (config.PROB_COMPRAR + config.PROB_ENTREGAR): # 0.45 + 0.25 = 0.70
                tipo_atencion = "entregar"
            else: # El 0.30 restante
                tipo_atencion = "retirar"
            
            # --- Lógica de Atención (Ayudante) ---
            if sim.ayudante.estado == "libre":
                sim.ayudante.estado = "ocupado"
                sim.ayudante.tarea_actual = tipo_atencion # <-- Guardamos qué está haciendo
                
                if tipo_atencion == "comprar":
                    calc_atencion = sim.calcular_tiempo_atencion_compra()
                    sim.tiempo_fin_atencion_ayudante = sim.reloj + calc_atencion["tiempo"]
                else: # Entregar o Retirar
                    calc_atencion = {"tiempo": config.ATENCION_SIMPLE, "rnd": None}
                    sim.tiempo_fin_atencion_ayudante = sim.reloj + config.ATENCION_SIMPLE
            else:
                # El ayudante está ocupado, el cliente va a la cola
                g_cola_ayudante_tareas.append(tipo_atencion) # <-- Agregamos la TAREA a la cola
                sim.cola_ayudante = len(g_cola_ayudante_tareas)
                calc_atencion = {"tiempo": 0, "rnd": None}
            
            # Lógica de "retirar" (esto estaba bien)
            if tipo_atencion == "retirar":
                sim.total_clientes_retirar += 1
                if sim.cola_retirar_reparado > 0:
                    sim.cola_retirar_reparado -= 1
                else:
                    sim.total_retirar_sin_stock += 1
            
            fila = sim.guardar_fila_vector_estado(iteracion, evento_actual)
            fila.rnd_llegada = calc_llegada["rnd"]
            fila.rnd_tipo_atencion = rnd_tipo_atencion
            fila.tipo_atencion_llegada = tipo_atencion
            fila.rnd_tiempo_atencion = calc_atencion["rnd"]


        elif evento_actual == "fin_atencion_ayudante":
            
            tarea_terminada = sim.ayudante.tarea_actual
            calc_atencion = {"tiempo": 0, "rnd": None} # RND para el que entra de la cola
            calc_reparacion_rnd = None # RND si el relojero arranca
            
            if tarea_terminada == "entregar":
                sim.cola_reparar += 1
                
                # --- ¡AQUÍ ESTÁ EL ARREGLO DEL BUG! ---
                # Si el relojero estaba libre, que arranque AHORA.
                if sim.relojero.estado == "libre" and sim.cola_reparar > 0:
                    sim.relojero.estado = "RR" # Reparando Reloj
                    sim.cola_reparar -= 1
                    
                    calc_reparacion = sim.calcular_tiempo_reparacion()
                    sim.tiempo_fin_reparacion = sim.reloj + calc_reparacion["tiempo"]
                    calc_reparacion_rnd = calc_reparacion["rnd"] # Guardamos el RND
                # --- FIN DEL ARREGLO ---

            
            # Ahora vemos si hay gente en la cola del ayudante
            if len(g_cola_ayudante_tareas) > 0:
                # Hay gente esperando, atendemos al primero (FCFS)
                tarea_siguiente = g_cola_ayudante_tareas.pop(0)
                sim.cola_ayudante = len(g_cola_ayudante_tareas)
                
                sim.ayudante.estado = "ocupado"
                sim.ayudante.tarea_actual = tarea_siguiente # <-- Guardamos la nueva tarea
                
                # Calcular tiempo para esta nueva tarea
                if tarea_siguiente == "comprar":
                    calc_atencion = sim.calcular_tiempo_atencion_compra()
                    sim.tiempo_fin_atencion_ayudante = sim.reloj + calc_atencion["tiempo"]
                else: # Entregar o Retirar
                    calc_atencion = {"tiempo": config.ATENCION_SIMPLE, "rnd": None}
                    sim.tiempo_fin_atencion_ayudante = sim.reloj + config.ATENCION_SIMPLE
            
            else:
                # No hay nadie en la cola
                sim.ayudante.estado = "libre"
                sim.ayudante.tarea_actual = None
                sim.tiempo_fin_atencion_ayudante = float('inf') # Desactivar
                # calc_atencion ya está en {0, None}
            
            fila = sim.guardar_fila_vector_estado(iteracion, evento_actual)
            fila.rnd_tiempo_atencion = calc_atencion["rnd"]
            fila.rnd_tiempo_reparacion = calc_reparacion_rnd # Asignamos el RND (será None si no arrancó)

        
        elif evento_actual == "fin_reparacion":
            
            sim.cola_retirar_reparado += 1
            rnd_refrigerio = random.random()
            calc_reparacion_rnd = None # RND si el relojero arranca de nuevo
            
            if rnd_refrigerio <= config.PROB_REFRIGERIO:
                sim.relojero.estado = "TR" # Tomando Refrigerio
                
                R_pendientes = sim.cola_reparar
                edo_resultado = utils.calcular_duracion_refrigerio(R_pendientes, h_integracion)
                
                sim.tiempo_fin_refrigerio = sim.reloj + edo_resultado["duracion"]
                sim.tiempo_fin_reparacion = float('inf')
                
                if edo_resultado["tipo"] == "cafe":
                    sim.total_cafecitos += 1
                
                sim.integraciones_edo.append({
                    "iteracion_id": iteracion,
                    "reloj_inicio": sim.reloj,
                    "R_usado": R_pendientes,
                    "pasos": edo_resultado["pasos"]
                })
                
                fila = sim.guardar_fila_vector_estado(iteracion, evento_actual)
                fila.rnd_refrigerio = rnd_refrigerio
                fila.rnd_cafe = edo_resultado["rnd_cafe"]
                
            else:
                # No toma refrigerio, chequear cola
                if sim.cola_reparar > 0:
                    sim.cola_reparar -= 1
                    sim.relojero.estado = "RR" # Reparando Reloj
                    calc_reparacion = sim.calcular_tiempo_reparacion()
                    sim.tiempo_fin_reparacion = sim.reloj + calc_reparacion["tiempo"]
                    calc_reparacion_rnd = calc_reparacion["rnd"]
                else:
                    sim.relojero.estado = "libre"
                    sim.tiempo_fin_reparacion = float('inf')
                    
                fila = sim.guardar_fila_vector_estado(iteracion, evento_actual)
                fila.rnd_refrigerio = rnd_refrigerio
                fila.rnd_tiempo_reparacion = calc_reparacion_rnd


        elif evento_actual == "fin_refrigerio":
            
            calc_reparacion_rnd = None
            
            if sim.cola_reparar > 0:
                sim.cola_reparar -= 1
                sim.relojero.estado = "RR"
                calc_reparacion = sim.calcular_tiempo_reparacion()
                sim.tiempo_fin_reparacion = sim.reloj + calc_reparacion["tiempo"]
                sim.tiempo_fin_refrigerio = float('inf')
                calc_reparacion_rnd = calc_reparacion["rnd"]
                
                fila = sim.guardar_fila_vector_estado(iteracion, evento_actual)
                fila.rnd_tiempo_reparacion = calc_reparacion_rnd
                
            else:
                sim.relojero.estado = "libre"
                sim.tiempo_fin_refrigerio = float('inf')
                sim.tiempo_fin_reparacion = float('inf')
                
                fila = sim.guardar_fila_vector_estado(iteracion, evento_actual)

        iteracion += 1
        
        # --- Lógica de Parada (X tiempo o N iteraciones) ---
        if (max_tiempo > 0 and sim.reloj >= max_tiempo):
            fila_final = sim.guardar_fila_vector_estado(iteracion, "Fin por Tiempo")
            break
        if (max_iteraciones > 0 and iteracion > max_iteraciones):
            fila_final = sim.guardar_fila_vector_estado(iteracion, "Fin por Iteraciones")
            break
            
    return sim