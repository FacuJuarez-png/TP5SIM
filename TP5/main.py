# gui_main.py
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading  # Para evitar que la GUI se congele
import queue      # Para comunicar el thread con la GUI
import pandas as pd
import motor      # Importamos tu motor
import config     # Importamos tu config

class AppSimulacion:
    def __init__(self, root):
        self.root = root
        self.root.title("Simulador Relojería B (Vector de Estado)")
        self.root.geometry("1000x800")

        # --- Frame de Parámetros ---
        frame_params = ttk.LabelFrame(root, text="1. Parámetros de Simulación")
        frame_params.pack(fill="x", padx=10, pady=5)

        # (X) Tiempo Máximo
        ttk.Label(frame_params, text="Tiempo Máx (X):").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.entry_x_tiempo = ttk.Entry(frame_params)
        self.entry_x_tiempo.grid(row=0, column=1, padx=5, pady=5)
        self.entry_x_tiempo.insert(0, "10000") # Valor por defecto

        # (N) Iteraciones Máximas
        ttk.Label(frame_params, text="Iteraciones Máx (N):").grid(row=0, column=2, padx=5, pady=5, sticky="w")
        self.entry_n_iter = ttk.Entry(frame_params)
        self.entry_n_iter.grid(row=0, column=3, padx=5, pady=5)
        self.entry_n_iter.insert(0, "50000") # Valor por defecto

        # (h) Paso de Integración
        ttk.Label(frame_params, text="Paso EDO (h):").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.entry_h_paso = ttk.Entry(frame_params)
        self.entry_h_paso.grid(row=1, column=1, padx=5, pady=5)
        self.entry_h_paso.insert(0, str(config.H_INTEGRACION)) # Default desde config

        # --- Frame de Reporte ---
        frame_reporte = ttk.LabelFrame(root, text="2. Parámetros de Reporte")
        frame_reporte.pack(fill="x", padx=10, pady=5)

        # (j) Iteración Inicial
        ttk.Label(frame_reporte, text="Iteración Inicial (j):").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.entry_j_iter = ttk.Entry(frame_reporte)
        self.entry_j_iter.grid(row=0, column=1, padx=5, pady=5)
        self.entry_j_iter.insert(0, "0") # Default

        # (i) Cantidad de Filas
        ttk.Label(frame_reporte, text="Mostrar Filas (i):").grid(row=0, column=2, padx=5, pady=5, sticky="w")
        self.entry_i_cant = ttk.Entry(frame_reporte)
        self.entry_i_cant.grid(row=0, column=3, padx=5, pady=5)
        self.entry_i_cant.insert(0, "30") # Default

        # --- Botón de Ejecución ---
        self.run_button = ttk.Button(root, text="▶ Ejecutar Simulación", command=self.iniciar_simulacion_thread)
        self.run_button.pack(fill="x", padx=10, pady=10, ipady=10)

        # --- Pestañas de Resultados ---
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(expand=True, fill="both", padx=10, pady=10)

        # Preparamos las pestañas que pide el TP
        self.tab_stats = scrolledtext.ScrolledText(self.notebook, wrap=tk.NONE, font=("Courier New", 9))
        self.tab_vector = scrolledtext.ScrolledText(self.notebook, wrap=tk.NONE, font=("Courier New", 9))
        self.tab_last_row = scrolledtext.ScrolledText(self.notebook, wrap=tk.NONE, font=("Courier New", 9))
        self.tab_edo = scrolledtext.ScrolledText(self.notebook, wrap=tk.NONE, font=("Courier New", 9))

        self.notebook.add(self.tab_stats, text="Estadísticas Finales")
        self.notebook.add(self.tab_vector, text="Vector de Estado (j ... j+i)")
        self.notebook.add(self.tab_last_row, text="Última Fila")
        self.notebook.add(self.tab_edo, text="Pasos Integración EDO")

        # Cola para la comunicación entre threads
        self.resultado_queue = queue.Queue()

    def limpiar_resultados(self):
        """ Borra el contenido de todas las pestañas de texto """
        self.tab_stats.config(state="normal")
        self.tab_stats.delete("1.0", tk.END)
        self.tab_stats.config(state="disabled")
        
        self.tab_vector.config(state="normal")
        self.tab_vector.delete("1.0", tk.END)
        self.tab_vector.config(state="disabled")

        self.tab_last_row.config(state="normal")
        self.tab_last_row.delete("1.0", tk.END)
        self.tab_last_row.config(state="disabled")

        self.tab_edo.config(state="normal")
        self.tab_edo.delete("1.0", tk.END)
        self.tab_edo.config(state="disabled")

    def get_parametros_gui(self):
        """ Lee los valores de los inputs de la GUI y los valida """
        try:
            params = {
                "X_tiempo": float(self.entry_x_tiempo.get() or 0),
                "N_iteraciones": int(self.entry_n_iter.get() or 0),
                "h_paso": float(self.entry_h_paso.get()),
                "j_iteracion": int(self.entry_j_iter.get()),
                "i_cantidad": int(self.entry_i_cant.get())
            }
            if params["X_tiempo"] == 0 and params["N_iteraciones"] == 0:
                messagebox.showerror("Error de Entrada", "Debe ingresar un Tiempo (X) o N° Iteraciones (N) mayor a cero.")
                return None
            return params
        except ValueError as e:
            messagebox.showerror("Error de Entrada", f"Valor inválido en los parámetros: {e}")
            return None

    def iniciar_simulacion_thread(self):
        """
        Función que se llama al presionar el botón.
        Inicia la simulación en un hilo separado para no congelar la GUI.
        """
        params = self.get_parametros_gui()
        if params is None:
            return

        # 1. Bloquear botón y limpiar resultados
        self.run_button.config(text="... Simulando ...", state="disabled")
        self.limpiar_resultados()
        
        # 2. Actualizar el config global con el 'h' de la GUI
        config.H_INTEGRACION = params["h_paso"]

        # 3. Iniciar el motor en un hilo (thread)
        threading.Thread(
            target=self.worker_simulacion, 
            args=(params,), 
            daemon=True
        ).start()

        # 4. Empezar a revisar la cola de resultados
        self.root.after(100, self.revisar_cola)

    def worker_simulacion(self, params):
        """
        El "trabajador" que corre en el hilo secundario.
        Llama al motor de simulación y pone el resultado en la cola.
        """
        try:
            # Esta es la llamada bloqueante a tu motor.py
            sim_completa = motor.ejecutar_simulacion(
                params["X_tiempo"],
                params["N_iteraciones"],
                params["h_paso"]
            )
            # Pone el resultado en la cola
            self.resultado_queue.put(sim_completa)
        except Exception as e:
            # Pone el error en la cola
            self.resultado_queue.put(e)

    def revisar_cola(self):
        """
        Revisa la cola cada 100ms para ver si el hilo trabajador terminó.
        """
        try:
            resultado = self.resultado_queue.get_nowait()
            
            # El trabajador terminó
            if isinstance(resultado, Exception):
                # Si fue un error
                messagebox.showerror("Error en Simulación", f"Falló el motor: {resultado}")
            else:
                # Si fue un éxito
                params = self.get_parametros_gui()
                self.mostrar_resultados(resultado, params)
            
            # Reactivar el botón
            self.run_button.config(text="▶ Ejecutar Simulación", state="normal")

        except queue.Empty:
            # El trabajador sigue corriendo, revisar de nuevo en 100ms
            self.root.after(100, self.revisar_cola)

    def mostrar_resultados(self, sim, params):
        """
        Toma el objeto 'sim' y formatea los resultados en las pestañas.
        """
        
        # Configurar Pandas para mostrar tablas lindas
        pd.set_option('display.max_rows', None)
        pd.set_option('display.max_columns', None)
        pd.set_option('display.width', 2000)
        pd.set_option('display.colheader_justify', 'left')

        # --- 1. Generar Reporte de Estadísticas ---
        stats_report = self.generar_reporte_stats(sim)
        self.tab_stats.config(state="normal")
        self.tab_stats.insert(tk.END, stats_report)
        self.tab_stats.config(state="disabled")

        # --- 2. Generar Vector de Estado (j a j+i) ---
        vector_report = self.generar_reporte_vector(sim, params["j_iteracion"], params["i_cantidad"])
        self.tab_vector.config(state="normal")
        self.tab_vector.insert(tk.END, vector_report)
        self.tab_vector.config(state="disabled")
        
        # --- 3. Generar Última Fila ---
        last_row_report = self.generar_reporte_ultima_fila(sim)
        self.tab_last_row.config(state="normal")
        self.tab_last_row.insert(tk.END, last_row_report)
        self.tab_last_row.config(state="disabled")

        # --- 4. Generar Reporte EDO ---
        edo_report = self.generar_reporte_edo(sim)
        self.tab_edo.config(state="normal")
        self.tab_edo.insert(tk.END, edo_report)
        self.tab_edo.config(state="disabled")

        # Cambiar a la pestaña de estadísticas
        self.notebook.select(self.tab_stats)

    
    # --- Funciones de Formateo (Lógica de 'imprimir' del main.py) ---

    def generar_reporte_stats(self, sim):
        """ Genera el texto para la pestaña de Estadísticas """
        tiempo_total = sim.reloj
        stats = sim.vector_de_estado[-1] # Última fila
        
        # 1. Probabilidad
        prob_retirar_sin_stock = 0
        if stats.total_clientes_retirar > 0:
            prob_retirar_sin_stock = (stats.total_retirar_sin_stock / stats.total_clientes_retirar)
        
        # 2. Ocupación
        porc_ocup_ayudante = (stats.tiempo_ocupado_ayudante / tiempo_total)
        porc_ocup_relojero = (stats.tiempo_ocupado_relojero / tiempo_total)
        
        # 3. Cafecitos
        total_dias = tiempo_total / (config.HORAS_POR_DIA * 60)
        promedio_cafecitos = 0
        if total_dias > 0:
            promedio_cafecitos = stats.total_cafecitos / total_dias
        
        # Formatear el string de salida
        reporte = (
            f"--- Resultados Finales de la Simulación ---\n"
            f"Tiempo total simulado: {tiempo_total:.2f} minutos ({total_dias:.2f} días de {config.HORAS_POR_DIA}hs)\n"
            f"Iteraciones (filas) generadas: {len(sim.vector_de_estado)}\n"
            f"---------------------------------------------------\n\n"
            
            f"1. Probabilidad de llegar a retirar y que el reloj no esté:\n"
            f"   (Clientes sin stock: {stats.total_retirar_sin_stock} / Total clientes retirar: {stats.total_clientes_retirar}) = {prob_retirar_sin_stock:.2%}\n\n"
            
            f"2. Porcentaje de ocupación del Ayudante:\n"
            f"   (Tiempo ocupado: {stats.tiempo_ocupado_ayudante:.2f} / Tiempo total: {tiempo_total:.2f}) = {porc_ocup_ayudante:.2%}\n\n"
            
            f"3. Porcentaje de ocupación del Relojero:\n"
            f"   (Tiempo ocupado: {stats.tiempo_ocupado_relojero:.2f} / Tiempo total: {tiempo_total:.2f}) = {porc_ocup_relojero:.2%}\n\n"
            
            f"4. Cantidad promedio de cafecitos por día:\n"
            f"   (Total cafés: {stats.total_cafecitos} / Total días: {total_dias:.2f}) = {promedio_cafecitos:.2f}\n"
        )
        return reporte

    def generar_reporte_vector(self, sim, j_iteracion, i_cantidad):
        """ Genera el texto para la pestaña de Vector de Estado """
        try:
            vector_df = pd.DataFrame([vars(fila) for fila in sim.vector_de_estado])
            
            # --- ¡CAMBIO AQUÍ! ---
            # Agregamos las columnas que te faltaban para poder debuggear
            columnas_vector = [
                'iteracion', 'reloj', 'evento', 
                'proxima_llegada', 'fin_atencion_ayudante', 'fin_reparacion', 'fin_refrigerio', 
                'estado_ayudante', 'tarea_ayudante', # <-- ¡NUEVA!
                'estado_relojero',
                'cola_ayudante', 'cola_reparar', 'cola_retirar_reparado',
                'rnd_llegada', 'rnd_tipo_atencion', 'tipo_atencion_llegada', # <-- ¡NUEVA!
                'rnd_refrigerio', 'rnd_cafe'
            ]
            
            # Seleccionar solo las columnas que existen
            columnas_existentes = [col for col in columnas_vector if col in vector_df.columns]
            filas_a_mostrar = vector_df.iloc[j_iteracion : j_iteracion + i_cantidad]
            
            return filas_a_mostrar[columnas_existentes].to_string(index=False)
        except Exception as e:
            return f"Error al generar el vector: {e}"

    def generar_reporte_ultima_fila(self, sim):
        """ Genera el texto para la pestaña de Última Fila """
        try:
            vector_df = pd.DataFrame([vars(fila) for fila in sim.vector_de_estado])
            
            # Columnas sin objetos temporales (RNDs, etc.)
            columnas_final = [
                'iteracion', 'reloj', 'evento', 'estado_ayudante', 'estado_relojero',
                'cola_ayudante', 'cola_reparar', 'cola_retirar_reparado',
                'total_cafecitos', 'tiempo_ocupado_ayudante', 'tiempo_ocupado_relojero',
                'total_clientes_retirar', 'total_retirar_sin_stock'
            ]
            
            columnas_existentes = [col for col in columnas_final if col in vector_df.columns]
            return vector_df.iloc[[-1]][columnas_existentes].to_string(index=False)
        except Exception as e:
            return f"Error al generar la última fila: {e}"
            
    def generar_reporte_edo(self, sim):
        """ Genera el texto para la pestaña de EDO """
        if not sim.integraciones_edo:
            return "No ocurrieron refrigerios (EDO) en esta simulación."
        
        reporte_total = ""
        for i, edo in enumerate(sim.integraciones_edo):
            reporte_total += (
                f"--- EDO #{i+1} (Inició en iteración: {edo['iteracion_id']}, "
                f"RelojLo: {edo['reloj_inicio']:.2f}, R={edo['R_usado']}) ---\n"
            )
            edo_df = pd.DataFrame(edo['pasos'])
            reporte_total += edo_df.to_string(index=False)
            reporte_total += "\n\n"
            
            if i > 20: # Limitar a mostrar las primeras 20 EDOs para no saturar
                reporte_total += f"...y {len(sim.integraciones_edo) - i - 1} más..."
                break
                
        return reporte_total


# --- Punto de entrada ---
if __name__ == "__main__":
    # Dependencias extra para la GUI (Pandas):
    # pip install pandas
    
    root = tk.Tk()
    app = AppSimulacion(root)
    root.mainloop()