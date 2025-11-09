# utils.py
import random
import config

def calcular_duracion_refrigerio(relojes_pendientes_R, h_step):
    """
    Resuelve la EDO por Euler, con un paso 'h' parametrizable.
    Devuelve la duración total y la lista de pasos para mostrar.
    """
    
    # 1. Elegir tipo de refrigerio y RND
    rnd_cafe = random.random()
    if rnd_cafe <= config.PROB_CAFE:
        C_objetivo = config.C_CAFE
        tipo = "cafe"
    else:
        C_objetivo = config.C_REFRESCO
        tipo = "refresco"
        
    # 2. Inicializar variables para Euler
    D_acumulado = 0.0
    t_refrigerio = 0.0  # 't' en la fórmula de la EDO
    pasos_integracion = []

    # 3. Resolver la EDO minuto a minuto (o 'h' por 'h')
    while D_acumulado < C_objetivo:
        
        # Ecuación: dD/dt = 0.4*C + t + a*R
        # La 't' en la EDO es el tiempo actual del refrigerio
        pendiente_dD_dt = (0.4 * C_objetivo) + t_refrigerio + (config.CONSTANTE_A * relojes_pendientes_R)
        
        # Guardamos el paso *antes* de actualizar
        # Esto es lo que pide el TP: "mostrar la integración"
        pasos_integracion.append({
            't': round(t_refrigerio, 4),
            'D_actual': round(D_acumulado, 4),
            'dD_dt_calculado': round(pendiente_dD_dt, 4),
            'D_proximo': round(D_acumulado + (pendiente_dD_dt * h_step), 4)
        })
        
        # Euler: D_nuevo = D_viejo + pendiente * paso
        D_acumulado += pendiente_dD_dt * h_step
        
        # Avanza el tiempo del refrigerio
        t_refrigerio += h_step
    
    return {
        "duracion": t_refrigerio,
        "tipo": tipo,
        "rnd_cafe": rnd_cafe,
        "pasos": pasos_integracion  # La tabla de integración
    }