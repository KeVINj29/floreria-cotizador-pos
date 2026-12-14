import os
import sys
import shutil
import sqlite3
import customtkinter as ctk
import tkinter.messagebox as msg

# Parche para el entorno virtual (solo en modo desarrollo)
if not getattr(sys, 'frozen', False):
    os.environ['TCL_LIBRARY'] = r"C:\Users\ramir\AppData\Local\Programs\Python\Python313\tcl\tcl8.6"
    os.environ['TK_LIBRARY'] = r"C:\Users\ramir\AppData\Local\Programs\Python\Python313\tcl\tk8.6"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class FloreriaApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("Sistema de Gestión - Florería V3 (PRO)")
        self.geometry("1100x720")
        
        # Resolver ruta robusta de base de datos en APPDATA para Windows
        self.db_name = self.obtener_ruta_db()
        self.iniciar_base_datos()
        
        # Estructuras de datos en memoria (Soportan categorías infinitas)
        self.db_categorias = []
        self.db_productos = {} # Formato: {"Flores": {"Rosa": 20, ...}, "Globos": {...}}
        self.db_mano_obra = {}
        
        self.pos_seleccion = {} # Formato: {"Flores Principales": {"Rosa": 1, ...}}
        
        self.cargar_datos()
        self.crear_interfaz()

    def obtener_ruta_db(self):
        # El archivo de base de datos se guardará en APPDATA para tener permisos de escritura
        appdata_dir = os.path.join(os.environ.get('APPDATA', os.path.expanduser('~')), 'FloreriaApp')
        os.makedirs(appdata_dir, exist_ok=True)
        db_path = os.path.join(appdata_dir, "floreria_v3.db")
        
        # Si la base de datos no existe en APPDATA, verificamos si hay una pre-sembrada en el paquete
        if not os.path.exists(db_path):
            if getattr(sys, 'frozen', False):
                base_path = sys._MEIPASS
            else:
                base_path = os.path.dirname(os.path.abspath(__file__))
                
            bundle_db = os.path.join(base_path, "floreria_v3.db")
            if os.path.exists(bundle_db):
                try:
                    shutil.copy(bundle_db, db_path)
                except Exception:
                    pass
        return db_path

    # ==========================================
    #       MOTOR DE BASE DE DATOS (AUTO-SETUP)
    # ==========================================
    def iniciar_base_datos(self):
        """Crea la BD y las tablas dinámicas si no existen"""
        with sqlite3.connect(self.db_name) as conn:
            c = conn.cursor()
            c.execute('CREATE TABLE IF NOT EXISTS Categorias (nombre TEXT PRIMARY KEY, orden INTEGER DEFAULT 0)')
            c.execute('CREATE TABLE IF NOT EXISTS Productos (id INTEGER PRIMARY KEY AUTOINCREMENT, categoria TEXT, nombre TEXT, precio REAL)')
            c.execute('CREATE TABLE IF NOT EXISTS Mano_Obra (nombre TEXT PRIMARY KEY, porcentaje REAL)')
            
            # Migración: Agregar columna orden si ya existía la BD vieja sin ella
            try:
                c.execute('ALTER TABLE Categorias ADD COLUMN orden INTEGER DEFAULT 0')
            except sqlite3.OperationalError:
                pass
                
            # Si la BD está vacía, le inyectamos tu inventario inicial
            c.execute("SELECT COUNT(*) FROM Categorias")
            if c.fetchone()[0] == 0:
                # 1. Categorías Base (con prioridad de orden para controlar organización)
                c.executemany("INSERT INTO Categorias (nombre, orden) VALUES (?, ?)", [("Flores Principales", 10), ("Follajes y Rellenos", 20), ("Materiales Extras", 30)])
                
                # 2. Productos Base
                productos_base = [
                    ("Flores Principales", "Rosa", 20.0), ("Flores Principales", "Girasol", 45.0), 
                    ("Flores Principales", "Gerbera", 28.0), ("Flores Principales", "Tulipán", 95.0),
                    ("Follajes y Rellenos", "Astromelia (varita)", 12.0), ("Follajes y Rellenos", "Nube (montoncito)", 3.0),
                    ("Materiales Extras", "Base sencilla", 40.0), ("Materiales Extras", "Papel para ramo", 25.0)
                ]
                c.executemany("INSERT INTO Productos (categoria, nombre, precio) VALUES (?, ?, ?)", productos_base)
                
                # 3. Mano de Obra Base
                mano_obra_base = [("Ramos pequeños", 15.0), ("Ramos grandes", 50.0), ("Eventos / Novias", 100.0)]
                c.executemany("INSERT INTO Mano_Obra (nombre, porcentaje) VALUES (?, ?)", mano_obra_base)
            conn.commit()

    def cargar_datos(self):
        """Lee la BD y actualiza la memoria del programa"""
        self.db_categorias.clear()
        self.db_productos.clear()
        self.db_mano_obra.clear()

        with sqlite3.connect(self.db_name) as conn:
            c = conn.cursor()
            
            # Cargar Categorías ordenadas por prioridad de orden
            c.execute("SELECT nombre FROM Categorias ORDER BY orden ASC, nombre ASC")
            for row in c.fetchall():
                cat_nombre = row[0]
                self.db_categorias.append(cat_nombre)
                self.db_productos[cat_nombre] = {} # Prepara el diccionario para sus productos
                
            # Cargar Productos
            c.execute("SELECT categoria, nombre, precio FROM Productos")
            for cat, nom, prec in c.fetchall():
                if cat in self.db_productos:
                    self.db_productos[cat][nom] = prec
                    
            # Cargar Mano de Obra
            c.execute("SELECT nombre, porcentaje FROM Mano_Obra")
            for nom, porc in c.fetchall():
                self.db_mano_obra[nom] = porc

    # ==========================================
    #             INTERFAZ GRÁFICA
    # ==========================================
    def crear_interfaz(self):
        self.tabview = ctk.CTkTabview(self)
        self.tabview.pack(padx=20, pady=20, fill="both", expand=True)
        
        self.tab_cotizador = self.tabview.add("🛒 Punto de Venta")
        self.tab_admin = self.tabview.add("⚙️ Administración")
        
        self.construir_pestaña_cotizador()
        self.construir_pestaña_admin()

    # --- PESTAÑA 1: COTIZADOR (SELECCIÓN POR CHECKS & LISTADO DINÁMICO) ---
    def construir_pestaña_cotizador(self):
        # Configurar columnas: 3 columnas layout
        self.tab_cotizador.grid_columnconfigure(0, weight=4) # Izquierda: Selector de artículos
        self.tab_cotizador.grid_columnconfigure(1, weight=3) # Medio: Cantidades
        self.tab_cotizador.grid_columnconfigure(2, weight=2) # Derecha: Resumen de cobro (más estrecho)
        self.tab_cotizador.grid_rowconfigure(0, weight=1)
        
        # COLUMNA 0: Panel de Selección (Izquierda)
        panel_izq = ctk.CTkFrame(self.tab_cotizador)
        panel_izq.grid(row=0, column=0, padx=8, pady=10, sticky="nsew")
        
        ctk.CTkLabel(panel_izq, text="🌸 1. Seleccionar Artículos", font=("Roboto", 18, "bold")).pack(anchor="w", padx=15, pady=(15, 2))
        ctk.CTkLabel(panel_izq, text="Elige los elementos del arreglo por sección:", font=("Roboto", 12), text_color="gray").pack(anchor="w", padx=15, pady=(0, 10))
        
        self.scroll_pos_categorias = ctk.CTkScrollableFrame(panel_izq)
        self.scroll_pos_categorias.pack(fill="both", expand=True, padx=10, pady=5)
        
        # COLUMNA 1: Panel de Cantidades (Medio)
        panel_medio = ctk.CTkFrame(self.tab_cotizador)
        panel_medio.grid(row=0, column=1, padx=8, pady=10, sticky="nsew")
        
        ctk.CTkLabel(panel_medio, text="📦 2. Cantidades", font=("Roboto", 18, "bold")).pack(anchor="w", padx=15, pady=(15, 2))
        ctk.CTkLabel(panel_medio, text="Ajusta la cantidad de cada artículo elegido:", font=("Roboto", 12), text_color="gray").pack(anchor="w", padx=15, pady=(0, 10))
        
        self.scroll_pos_cantidades = ctk.CTkScrollableFrame(panel_medio)
        self.scroll_pos_cantidades.pack(fill="both", expand=True, padx=10, pady=5)
        
        # COLUMNA 2: Panel de Resumen (Derecha - Más pequeño)
        panel_der = ctk.CTkFrame(self.tab_cotizador)
        panel_der.grid(row=0, column=2, padx=8, pady=10, sticky="nsew")
        
        ctk.CTkLabel(panel_der, text="📋 3. Resumen", font=("Roboto", 18, "bold")).pack(pady=(15, 10))
        
        # Selección de mano de obra
        ctk.CTkLabel(panel_der, text="Mano de Obra:", font=("Roboto", 12)).pack(anchor="w", padx=15, pady=(5, 2))
        self.combo_pos_obra = ctk.CTkComboBox(panel_der, values=list(self.db_mano_obra.keys()), state="readonly", command=self.recalcular_totales_pos, height=28)
        self.combo_pos_obra.pack(fill="x", padx=15, pady=(0, 15))
        if list(self.db_mano_obra.keys()):
            self.combo_pos_obra.set(list(self.db_mano_obra.keys())[0])
            
        # Separador visual
        ctk.CTkFrame(panel_der, height=1, fg_color="gray").pack(fill="x", padx=15, pady=10)
        
        # Etiquetas de desglose de totales
        self.lbl_subtotal_pos = ctk.CTkLabel(panel_der, text="Subtotal: $0.00", font=("Roboto", 13), anchor="w")
        self.lbl_subtotal_pos.pack(fill="x", padx=15, pady=4)
        
        self.lbl_porcentaje_pos = ctk.CTkLabel(panel_der, text="Mano Obra: $0.00", font=("Roboto", 13), anchor="w")
        self.lbl_porcentaje_pos.pack(fill="x", padx=15, pady=4)
        
        self.lbl_total_pos = ctk.CTkLabel(panel_der, text="TOTAL:\n$0.00", font=("Roboto", 20, "bold"), text_color="gold", justify="left", anchor="w")
        self.lbl_total_pos.pack(fill="x", padx=15, pady=15)
        
        # Botones de acción del Punto de Venta
        frame_acciones = ctk.CTkFrame(panel_der, fg_color="transparent")
        frame_acciones.pack(fill="x", padx=15, pady=10)
        
        btn_cobrar = ctk.CTkButton(frame_acciones, text="💵 Cobrar", font=("Roboto", 13, "bold"), fg_color="green", hover_color="darkgreen", height=38, command=self.generar_cobro_pos)
        btn_cobrar.pack(fill="x", pady=5)
        
        btn_limpiar = ctk.CTkButton(frame_acciones, text="🗑️ Limpiar", font=("Roboto", 12), fg_color="#8B0000", hover_color="#5C0000", height=32, command=self.limpiar_pos_completo)
        btn_limpiar.pack(fill="x", pady=5)
        
        # Estructuras de rastreo específicas para el Punto de Venta
        self.pos_checkboxes = {}
        self.pos_entries = {}
        self.pos_items_frames = {}
        
        self.construir_pos_categorias_cards()
        self.redibujar_cantidades_seleccionadas()
        self.recalcular_totales_pos()

    def construir_pos_categorias_cards(self):
        for w in self.scroll_pos_categorias.winfo_children():
            w.destroy()
            
        self.pos_checkboxes.clear()
        
        if not self.db_categorias:
            ctk.CTkLabel(self.scroll_pos_categorias, text="Sin categorías.", text_color="gray").pack(pady=15)
            return
            
        for cat in self.db_categorias:
            # Card Contenedora de la categoría
            card = ctk.CTkFrame(self.scroll_pos_categorias, border_width=1, border_color="#3a3a3a")
            card.pack(fill="x", pady=6, padx=4)
            
            # Fila Superior: Nombre de categoría y Botón para desplegar selector
            header_row = ctk.CTkFrame(card, fg_color="transparent")
            header_row.pack(fill="x", padx=8, pady=8)
            
            ctk.CTkLabel(header_row, text=cat, font=("Roboto", 14, "bold")).pack(side="left", padx=2)
            
            # Color rosa claro para el botón de artículos
            btn_toggle = ctk.CTkButton(header_row, text="🔽 Artículos", width=90, font=("Roboto", 11), fg_color="#F48FB1", hover_color="#E91E63")
            btn_toggle.pack(side="right", padx=2)
            
            # Contenedor desplegable (Selector de checkboxes) - Oculto por defecto
            selector_frame = ctk.CTkFrame(card, fg_color="#212121", border_width=1, border_color="#444444")
            btn_toggle.configure(command=lambda sf=selector_frame, btn=btn_toggle: self.toggle_selector_frame(sf, btn))
            
            # Cargar los productos de la categoría como checkboxes tipo To-Do
            prods = list(self.db_productos.get(cat, {}).keys())
            if prods:
                for prod in prods:
                    qty_active = self.pos_seleccion.get(cat, {}).get(prod)
                    var = ctk.IntVar(value=1 if qty_active is not None else 0)
                    # Color rosa claro para los checkboxes seleccionados
                    cb = ctk.CTkCheckBox(selector_frame, text=f"{prod} (${self.db_productos[cat][prod]:.2f})", variable=var,
                                         command=lambda c=cat, p=prod, v=var: self.on_checkbox_toggled(c, p, v), fg_color="#F48FB1")
                    cb.pack(anchor="w", padx=12, pady=4)
                    self.pos_checkboxes[(cat, prod)] = (cb, var)
            else:
                ctk.CTkLabel(selector_frame, text="Sin productos.", text_color="gray", font=("Roboto", 11)).pack(pady=5)

    def toggle_selector_frame(self, frame, button):
        if frame.winfo_ismapped():
            frame.pack_forget()
            button.configure(text="🔽 Artículos")
        else:
            frame.pack(fill="x", padx=10, pady=(0, 8))
            button.configure(text="🔼 Cerrar")

    def on_checkbox_toggled(self, cat, prod, var):
        state = var.get()
        if state == 1:
            # Seleccionado -> Inicializar cantidad en 1
            self.pos_seleccion.setdefault(cat, {})[prod] = 1
        else:
            # Deseleccionado -> Quitar de la selección activa
            if cat in self.pos_seleccion and prod in self.pos_seleccion[cat]:
                self.pos_seleccion[cat].pop(prod)
                if not self.pos_seleccion[cat]:
                    self.pos_seleccion.pop(cat)
                    
        self.redibujar_cantidades_seleccionadas()
        self.recalcular_totales_pos()

    def redibujar_cantidades_seleccionadas(self):
        for w in self.scroll_pos_cantidades.winfo_children():
            w.destroy()
            
        self.pos_entries.clear()
        
        total_items = 0
        for cat, prods in self.pos_seleccion.items():
            total_items += len(prods)
            
        if total_items == 0:
            ctk.CTkLabel(self.scroll_pos_cantidades, text="No hay artículos en el arreglo.", text_color="gray").pack(pady=30)
            return
            
        for cat, prods in self.pos_seleccion.items():
            # Encabezado para separar visualmente por categoría - Letras en rosa claro (#F48FB1)
            cat_header = ctk.CTkFrame(self.scroll_pos_cantidades, fg_color="transparent")
            cat_header.pack(fill="x", pady=(8, 2))
            ctk.CTkLabel(cat_header, text=cat, font=("Roboto", 12, "bold", "underline"), text_color="#F48FB1").pack(anchor="w", padx=5)
            
            for prod, qty in prods.items():
                row = ctk.CTkFrame(self.scroll_pos_cantidades, fg_color="transparent", border_width=1, border_color="#3a3a3a")
                row.pack(fill="x", pady=3, padx=2)
                
                precio = self.db_productos.get(cat, {}).get(prod, 0.0)
                
                # Nombre del producto e información del precio
                info_text = f"{prod}\n${precio:.2f} c/u"
                ctk.CTkLabel(row, text=info_text, font=("Roboto", 12), anchor="w", justify="left").pack(side="left", padx=10, pady=5)
                
                # Entrada de cantidad
                frame_entry = ctk.CTkFrame(row, fg_color="transparent")
                frame_entry.pack(side="right", padx=5)
                
                ctk.CTkLabel(frame_entry, text="Cant:").pack(side="left", padx=2)
                entry = ctk.CTkEntry(frame_entry, width=50, height=22)
                entry.insert(0, str(qty))
                entry.pack(side="left", padx=2)
                
                # Escucha cambios para actualizar subtotal y total dinámicamente
                entry.bind("<KeyRelease>", lambda event, c=cat, p=prod, e=entry: self.on_pos_qty_entry_changed(c, p, e))
                self.pos_entries[(cat, prod)] = entry
                
                # Botón rápido para deseleccionar (quitar)
                btn_remove = ctk.CTkButton(row, text="❌", width=20, height=20, fg_color="#8B0000", hover_color="#5C0000",
                                           command=lambda c=cat, p=prod: self.deseleccionar_item_rapido(c, p))
                btn_remove.pack(side="right", padx=5)

    def on_pos_qty_entry_changed(self, cat, prod, entry):
        val = entry.get().strip()
        if not val:
            return
        try:
            cant = int(val)
            if cant > 0:
                self.pos_seleccion.setdefault(cat, {})[prod] = cant
                self.recalcular_totales_pos()
        except ValueError:
            pass

    def deseleccionar_item_rapido(self, cat, prod):
        # Actualizar el checkbox gráfico en el selector de la izquierda
        if (cat, prod) in self.pos_checkboxes:
            cb, var = self.pos_checkboxes[(cat, prod)]
            var.set(0)
            
        # Remover del diccionario de selección
        if cat in self.pos_seleccion and prod in self.pos_seleccion[cat]:
            self.pos_seleccion[cat].pop(prod)
            if not self.pos_seleccion[cat]:
                self.pos_seleccion.pop(cat)
                
        # Re-dibujar las cantidades
        self.redibujar_cantidades_seleccionadas()
        self.recalcular_totales_pos()

    def recalcular_totales_pos(self, *args):
        subtotal = 0.0
        
        # Sincronizar cantidades desde las entradas activas
        for (cat, prod), entry in list(self.pos_entries.items()):
            try:
                if cat in self.pos_seleccion and prod in self.pos_seleccion[cat]:
                    val = entry.get().strip()
                    if val.isdigit():
                        cant = int(val)
                        if cant > 0:
                            self.pos_seleccion[cat][prod] = cant
            except Exception:
                pass
                
        # Calcular el subtotal sumado
        for cat, prods in self.pos_seleccion.items():
            for prod, qty in prods.items():
                precio = self.db_productos.get(cat, {}).get(prod, 0.0)
                subtotal += precio * qty
                
        obra_nombre = self.combo_pos_obra.get()
        porcentaje = 0.0
        if obra_nombre and obra_nombre in self.db_mano_obra:
            porcentaje = self.db_mano_obra[obra_nombre]
            
        cargo_obra = subtotal * (porcentaje / 100.0)
        total = subtotal + cargo_obra
        
        self.lbl_subtotal_pos.configure(text=f"Subtotal: ${subtotal:.2f}")
        self.lbl_porcentaje_pos.configure(text=f"Mano Obra (+{porcentaje:.1f}%): ${cargo_obra:.2f}")
        self.lbl_total_pos.configure(text=f"TOTAL:\n${total:.2f}")

    def generar_cobro_pos(self):
        total_items = 0
        for cat, prods in self.pos_seleccion.items():
            total_items += len(prods)
            
        if total_items == 0:
            msg.showwarning("Ticket Vacío", "No has seleccionado ningún artículo para cobrar.")
            return
            
        invalidos = []
        for (cat, prod), entry in self.pos_entries.items():
            if cat in self.pos_seleccion and prod in self.pos_seleccion[cat]:
                val = entry.get().strip()
                if not val.isdigit() or int(val) <= 0:
                    invalidos.append(f"{prod} ({cat})")
                    
        if invalidos:
            msg.showwarning("Error de Cantidad", f"Las cantidades para los siguientes artículos son inválidas:\n{', '.join(invalidos)}\n\nPor favor ingresa números enteros mayores a 0.")
            return
            
        subtotal = 0.0
        detalles_ticket = []
        for cat, prods in self.pos_seleccion.items():
            for prod, qty in prods.items():
                precio = self.db_productos.get(cat, {}).get(prod, 0.0)
                sub = precio * qty
                subtotal += sub
                detalles_ticket.append(f"- {qty}x {prod} (${precio:.2f} c/u) = ${sub:.2f}")
                
        obra_nombre = self.combo_pos_obra.get()
        porcentaje = self.db_mano_obra.get(obra_nombre, 0.0)
        cargo_obra = subtotal * (porcentaje / 100.0)
        total = subtotal + cargo_obra
        
        detalle_str = "\n".join(detalles_ticket)
        resumen_msg = f"Detalle de Venta:\n{detalle_str}\n\nSubtotal: ${subtotal:.2f}\nMano de Obra ({obra_nombre} +{porcentaje}%): ${cargo_obra:.2f}\n\nTOTAL COBRADO: ${total:.2f}"
        
        msg.showinfo("Cobro Generado", resumen_msg)
        self.limpiar_pos_completo()

    def limpiar_pos_completo(self):
        self.pos_seleccion.clear()
        self.pos_entries.clear()
        self.construir_pos_categorias_cards()
        self.redibujar_cantidades_seleccionadas()
        self.recalcular_totales_pos()

    # --- PESTAÑA 2: ADMINISTRACIÓN (CRUD COMPLETO Y MEJORADO) ---
    def construir_pestaña_admin(self):
        for w in self.tab_admin.winfo_children():
            w.destroy()
            
        scroll_admin = ctk.CTkScrollableFrame(self.tab_admin)
        scroll_admin.pack(fill="both", expand=True, padx=10, pady=10)

        ctk.CTkLabel(scroll_admin, text="⚙️ Panel de Control General", font=("Roboto", 22, "bold")).pack(pady=15)

        # SECCIÓN 1: GESTIÓN DE CATEGORÍAS
        f_cat = ctk.CTkFrame(scroll_admin, border_width=1, border_color="#3a3a3a")
        f_cat.pack(fill="x", pady=10, padx=15)
        # Letras en rosa claro (#F48FB1)
        ctk.CTkLabel(f_cat, text="📁 Gestión de Categorías de Inventario", font=("Roboto", 18, "bold"), text_color="#F48FB1").pack(anchor="w", padx=15, pady=(10, 5))
        
        # SUB-SECCIÓN A: CREAR NUEVA CATEGORÍA
        f_cat_crear = ctk.CTkFrame(f_cat, fg_color="#1d1d1d", border_width=1, border_color="#444444")
        f_cat_crear.pack(fill="x", padx=15, pady=8)
        ctk.CTkLabel(f_cat_crear, text="➕ Crear Nueva Categoría", font=("Roboto", 14, "bold"), text_color="#F48FB1").pack(anchor="w", padx=15, pady=(8, 2))
        
        row_cc = ctk.CTkFrame(f_cat_crear, fg_color="transparent")
        row_cc.pack(fill="x", padx=15, pady=(5, 10))
        
        ctk.CTkLabel(row_cc, text="Nombre Categoría:").pack(side="left", padx=(0,5))
        self.entry_nueva_cat = ctk.CTkEntry(row_cc, placeholder_text="Ej. Globos, Peluches...", width=220)
        self.entry_nueva_cat.pack(side="left", padx=(0,15))
        
        ctk.CTkLabel(row_cc, text="Prioridad (Orden):").pack(side="left", padx=(0,5))
        self.entry_nueva_cat_orden = ctk.CTkEntry(row_cc, width=60)
        self.entry_nueva_cat_orden.insert(0, "0")
        self.entry_nueva_cat_orden.pack(side="left", padx=(0,20))
        
        ctk.CTkButton(row_cc, text="Crear Categoría", font=("Roboto", 12, "bold"), command=self.crud_crear_categoria, width=130).pack(side="left")

        # SUB-SECCIÓN B: ACTUALIZAR O ELIMINAR CATEGORÍA
        f_cat_edit = ctk.CTkFrame(f_cat, fg_color="#1d1d1d", border_width=1, border_color="#444444")
        f_cat_edit.pack(fill="x", padx=15, pady=(8, 15))
        ctk.CTkLabel(f_cat_edit, text="⚙️ Modificar o Eliminar Categoría Existente", font=("Roboto", 14, "bold"), text_color="#F48FB1").pack(anchor="w", padx=15, pady=(8, 2))
        
        row_ce1 = ctk.CTkFrame(f_cat_edit, fg_color="transparent")
        row_ce1.pack(fill="x", padx=15, pady=5)
        
        ctk.CTkLabel(row_ce1, text="Selecciona Categoría:").pack(side="left", padx=(0,5))
        self.combo_admin_cat_modify = ctk.CTkComboBox(row_ce1, values=self.db_categorias, state="readonly", command=self.cargar_datos_categoria_form, width=220)
        self.combo_admin_cat_modify.pack(side="left", padx=(0,15))
        
        row_ce2 = ctk.CTkFrame(f_cat_edit, fg_color="transparent")
        row_ce2.pack(fill="x", padx=15, pady=(5, 10))
        
        ctk.CTkLabel(row_ce2, text="Nuevo Nombre:").pack(side="left", padx=(0,5))
        self.entry_admin_cat_nom = ctk.CTkEntry(row_ce2, width=220)
        self.entry_admin_cat_nom.pack(side="left", padx=(0,15))
        
        ctk.CTkLabel(row_ce2, text="Nueva Prioridad:").pack(side="left", padx=(0,5))
        self.entry_admin_cat_orden = ctk.CTkEntry(row_ce2, width=60)
        self.entry_admin_cat_orden.pack(side="left", padx=(0,20))
        
        ctk.CTkButton(row_ce2, text="💾 Actualizar", font=("Roboto", 12, "bold"), fg_color="#0052cc", hover_color="#0040a3", command=self.crud_actualizar_categoria, width=110).pack(side="left", padx=(0,10))
        ctk.CTkButton(row_ce2, text="❌ Eliminar", font=("Roboto", 12, "bold"), fg_color="#8B0000", hover_color="#5C0000", command=self.crud_eliminar_categoria, width=100).pack(side="left")

        # SECCIÓN 2: GESTIÓN DE PRODUCTOS
        f_prod = ctk.CTkFrame(scroll_admin, border_width=1, border_color="#3a3a3a")
        f_prod.pack(fill="x", pady=10, padx=15)
        ctk.CTkLabel(f_prod, text="📦 Gestión de Productos", font=("Roboto", 18, "bold"), text_color="#F48FB1").pack(anchor="w", padx=15, pady=(10, 5))
        
        # SUB-SECCIÓN A: CREAR NUEVO PRODUCTO
        f_prod_crear = ctk.CTkFrame(f_prod, fg_color="#1d1d1d", border_width=1, border_color="#444444")
        f_prod_crear.pack(fill="x", padx=15, pady=8)
        ctk.CTkLabel(f_prod_crear, text="➕ Crear Nuevo Producto", font=("Roboto", 14, "bold"), text_color="#F48FB1").pack(anchor="w", padx=15, pady=(8, 2))
        
        row_c1 = ctk.CTkFrame(f_prod_crear, fg_color="transparent")
        row_c1.pack(fill="x", padx=15, pady=5)
        
        ctk.CTkLabel(row_c1, text="Categoría:").pack(side="left", padx=(0,5))
        self.combo_crear_prod_cat = ctk.CTkComboBox(row_c1, values=self.db_categorias, state="readonly", width=180)
        self.combo_crear_prod_cat.pack(side="left", padx=(0,15))
        
        ctk.CTkLabel(row_c1, text="Nombre:").pack(side="left", padx=(0,5))
        self.entry_crear_prod_nom = ctk.CTkEntry(row_c1, width=180, placeholder_text="Nombre del producto")
        self.entry_crear_prod_nom.pack(side="left", padx=(0,15))
        
        ctk.CTkLabel(row_c1, text="Costo ($):").pack(side="left", padx=(0,5))
        self.entry_crear_prod_prec = ctk.CTkEntry(row_c1, width=70, placeholder_text="0.00")
        self.entry_crear_prod_prec.pack(side="left", padx=(0,15))
        
        ctk.CTkButton(row_c1, text="Crear Producto", font=("Roboto", 12, "bold"), command=self.crud_crear_producto, width=120).pack(side="left")

        # SUB-SECCIÓN B: ACTUALIZAR O ELIMINAR PRODUCTO EXISTENTE
        f_prod_edit = ctk.CTkFrame(f_prod, fg_color="#1d1d1d", border_width=1, border_color="#444444")
        f_prod_edit.pack(fill="x", padx=15, pady=(8, 15))
        ctk.CTkLabel(f_prod_edit, text="⚙️ Modificar o Eliminar Producto Existente", font=("Roboto", 14, "bold"), text_color="#F48FB1").pack(anchor="w", padx=15, pady=(8, 2))
        
        row_e1 = ctk.CTkFrame(f_prod_edit, fg_color="transparent")
        row_e1.pack(fill="x", padx=15, pady=5)
        
        ctk.CTkLabel(row_e1, text="Categoría:").pack(side="left", padx=(0,5))
        self.combo_admin_cat = ctk.CTkComboBox(row_e1, values=self.db_categorias, state="readonly", command=self.actualizar_combo_admin_items, width=180)
        self.combo_admin_cat.pack(side="left", padx=(0,15))
        
        ctk.CTkLabel(row_e1, text="Producto a Editar:").pack(side="left", padx=(0,5))
        self.combo_admin_item = ctk.CTkComboBox(row_e1, values=[], state="readonly", command=self.cargar_datos_producto_form, width=180)
        self.combo_admin_item.pack(side="left", padx=(0,15))
        
        row_e2 = ctk.CTkFrame(f_prod_edit, fg_color="transparent")
        row_e2.pack(fill="x", padx=15, pady=(5, 10))
        
        ctk.CTkLabel(row_e2, text="Nuevo Nombre:").pack(side="left", padx=(0,5))
        self.entry_admin_prod_nom = ctk.CTkEntry(row_e2, width=180)
        self.entry_admin_prod_nom.pack(side="left", padx=(0,15))
        
        ctk.CTkLabel(row_e2, text="Nuevo Costo ($):").pack(side="left", padx=(0,5))
        self.entry_admin_prod_prec = ctk.CTkEntry(row_e2, width=70)
        self.entry_admin_prod_prec.pack(side="left", padx=(0,20))
        
        ctk.CTkButton(row_e2, text="💾 Actualizar", font=("Roboto", 12, "bold"), fg_color="#0052cc", hover_color="#0040a3", command=self.crud_actualizar_producto, width=110).pack(side="left", padx=(0,10))
        ctk.CTkButton(row_e2, text="❌ Eliminar", font=("Roboto", 12, "bold"), fg_color="#8B0000", hover_color="#5C0000", command=self.crud_eliminar_producto, width=100).pack(side="left")

        # SECCIÓN 3: GESTIÓN DE MANO DE OBRA
        f_obra = ctk.CTkFrame(scroll_admin, border_width=1, border_color="#3a3a3a")
        f_obra.pack(fill="x", pady=10, padx=15)
        ctk.CTkLabel(f_obra, text="🛠️ Gestión de Mano de Obra (Cobros de Dificultad)", font=("Roboto", 18, "bold"), text_color="#F48FB1").pack(anchor="w", padx=15, pady=(10, 5))
        
        # SUB-SECCIÓN A: CREAR NUEVA DIFICULTAD
        f_obra_crear = ctk.CTkFrame(f_obra, fg_color="#1d1d1d", border_width=1, border_color="#444444")
        f_obra_crear.pack(fill="x", padx=15, pady=8)
        ctk.CTkLabel(f_obra_crear, text="➕ Crear Nueva Dificultad", font=("Roboto", 14, "bold"), text_color="#F48FB1").pack(anchor="w", padx=15, pady=(8, 2))
        
        row_oc1 = ctk.CTkFrame(f_obra_crear, fg_color="transparent")
        row_oc1.pack(fill="x", padx=15, pady=5)
        
        ctk.CTkLabel(row_oc1, text="Nombre Dificultad:").pack(side="left", padx=(0,5))
        self.entry_crear_obra_nom = ctk.CTkEntry(row_oc1, width=220, placeholder_text="Ej. Ramos especiales")
        self.entry_crear_obra_nom.pack(side="left", padx=(0,15))
        
        ctk.CTkLabel(row_oc1, text="Porcentaje extra (%):").pack(side="left", padx=(0,5))
        self.entry_crear_obra_porc = ctk.CTkEntry(row_oc1, width=70, placeholder_text="0.0")
        self.entry_crear_obra_porc.pack(side="left", padx=(0,15))
        
        ctk.CTkButton(row_oc1, text="Crear Mano de Obra", font=("Roboto", 12, "bold"), command=self.crud_crear_obra, width=140).pack(side="left")

        # SUB-SECCIÓN B: ACTUALIZAR O ELIMINAR DIFICULTAD EXISTENTE
        f_obra_edit = ctk.CTkFrame(f_obra, fg_color="#1d1d1d", border_width=1, border_color="#444444")
        f_obra_edit.pack(fill="x", padx=15, pady=(8, 15))
        ctk.CTkLabel(f_obra_edit, text="⚙️ Modificar o Eliminar Dificultad Existente", font=("Roboto", 14, "bold"), text_color="#F48FB1").pack(anchor="w", padx=15, pady=(8, 2))
        
        row_oe1 = ctk.CTkFrame(f_obra_edit, fg_color="transparent")
        row_oe1.pack(fill="x", padx=15, pady=5)
        
        ctk.CTkLabel(row_oe1, text="Dificultad a Editar:").pack(side="left", padx=(0,5))
        self.combo_admin_obra = ctk.CTkComboBox(row_oe1, values=list(self.db_mano_obra.keys()), state="readonly", command=self.cargar_datos_obra_form, width=220)
        self.combo_admin_obra.pack(side="left", padx=(0,15))
        
        row_oe2 = ctk.CTkFrame(f_obra_edit, fg_color="transparent")
        row_oe2.pack(fill="x", padx=15, pady=(5, 10))
        
        ctk.CTkLabel(row_oe2, text="Nuevo Nombre:").pack(side="left", padx=(0,5))
        self.entry_admin_obra_nom = ctk.CTkEntry(row_oe2, width=220)
        self.entry_admin_obra_nom.pack(side="left", padx=(0,15))
        
        ctk.CTkLabel(row_oe2, text="Nuevo Porcentaje (%):").pack(side="left", padx=(0,5))
        self.entry_admin_obra_porc = ctk.CTkEntry(row_oe2, width=70)
        self.entry_admin_obra_porc.pack(side="left", padx=(0,20))
        
        ctk.CTkButton(row_oe2, text="💾 Actualizar", font=("Roboto", 12, "bold"), fg_color="#0052cc", hover_color="#0040a3", command=self.crud_actualizar_obra, width=110).pack(side="left", padx=(0,10))
        ctk.CTkButton(row_oe2, text="❌ Eliminar", font=("Roboto", 12, "bold"), fg_color="#8B0000", hover_color="#5C0000", command=self.crud_eliminar_obra, width=100).pack(side="left")

        # Cargar valores iniciales en los CRUDs
        if self.db_categorias:
            self.combo_crear_prod_cat.configure(values=self.db_categorias)
            self.combo_crear_prod_cat.set(self.db_categorias[0])
            self.combo_admin_cat_modify.configure(values=self.db_categorias)
            self.combo_admin_cat_modify.set(self.db_categorias[0])
            self.cargar_datos_categoria_form(self.db_categorias[0])
            
            self.combo_admin_cat.set(self.db_categorias[0])
            self.actualizar_combo_admin_items(self.db_categorias[0])
            
        obras = list(self.db_mano_obra.keys())
        if obras:
            self.combo_admin_obra.set(obras[0])
            self.cargar_datos_obra_form(obras[0])

    # --- LÓGICA DEL CRUD (BACKEND) ---
    def refrescar_todo_el_sistema(self):
        self.cargar_datos()
        
        # 1. Refrescar POS
        self.construir_pos_categorias_cards()
        self.redibujar_cantidades_seleccionadas()
        self.recalcular_totales_pos()
        
        # 2. Refrescar CRUD de Categorías
        self.combo_admin_cat_modify.configure(values=self.db_categorias)
        cat_modify = self.combo_admin_cat_modify.get()
        if cat_modify not in self.db_categorias and self.db_categorias:
            self.combo_admin_cat_modify.set(self.db_categorias[0])
            self.cargar_datos_categoria_form(self.db_categorias[0])
        elif not self.db_categorias:
            self.combo_admin_cat_modify.set("")
            self.entry_admin_cat_nom.delete(0, "end")
            self.entry_admin_cat_orden.delete(0, "end")
            
        # 3. Refrescar CRUD de Productos
        self.combo_crear_prod_cat.configure(values=self.db_categorias)
        if self.db_categorias:
            self.combo_crear_prod_cat.set(self.db_categorias[0])
            
        self.combo_admin_cat.configure(values=self.db_categorias)
        cat_admin = self.combo_admin_cat.get()
        if cat_admin not in self.db_categorias and self.db_categorias:
            self.combo_admin_cat.set(self.db_categorias[0])
        self.actualizar_combo_admin_items(self.combo_admin_cat.get())
        
        # 4. Refrescar CRUD de Mano de Obra
        obras = list(self.db_mano_obra.keys())
        self.combo_admin_obra.configure(values=obras)
        obra_actual = self.combo_admin_obra.get()
        if obra_actual not in obras and obras:
            self.combo_admin_obra.set(obras[0])
            self.cargar_datos_obra_form(obras[0])
        elif not obras:
            self.combo_admin_obra.set("")
            self.entry_admin_obra_nom.delete(0, "end")
            self.entry_admin_obra_porc.delete(0, "end")

    def cargar_datos_categoria_form(self, nombre):
        if not nombre:
            nombre = self.combo_admin_cat_modify.get()
        if nombre:
            with sqlite3.connect(self.db_name) as conn:
                c = conn.cursor()
                c.execute("SELECT orden FROM Categorias WHERE nombre = ?", (nombre,))
                row = c.fetchone()
                orden = row[0] if row else 0
                
            self.entry_admin_cat_nom.delete(0, "end")
            self.entry_admin_cat_nom.insert(0, nombre)
            self.entry_admin_cat_orden.delete(0, "end")
            self.entry_admin_cat_orden.insert(0, str(orden))

    def crud_crear_categoria(self):
        nueva_cat = self.entry_nueva_cat.get().strip()
        if not nueva_cat:
            msg.showwarning("Error", "El nombre de la categoría no puede estar vacío.")
            return
            
        val_orden = self.entry_nueva_cat_orden.get().strip()
        orden = 0
        if val_orden.isdigit():
            orden = int(val_orden)
            
        with sqlite3.connect(self.db_name) as conn:
            try:
                conn.cursor().execute("INSERT INTO Categorias (nombre, orden) VALUES (?, ?)", (nueva_cat, orden))
                conn.commit()
                msg.showinfo("Éxito", f"Categoría '{nueva_cat}' agregada con prioridad {orden}.")
                self.entry_nueva_cat.delete(0, "end")
                self.entry_nueva_cat_orden.delete(0, "end")
                self.entry_nueva_cat_orden.insert(0, "0")
                self.refrescar_todo_el_sistema()
            except sqlite3.IntegrityError:
                msg.showwarning("Error", "Esa categoría ya existe.")

    def crud_actualizar_categoria(self):
        cat_original = self.combo_admin_cat_modify.get()
        if not cat_original:
            return
            
        cat_nueva = self.entry_admin_cat_nom.get().strip()
        if not cat_nueva:
            msg.showwarning("Error", "El nombre de la categoría no puede estar vacío.")
            return
            
        val_orden = self.entry_admin_cat_orden.get().strip()
        orden = 0
        if val_orden.isdigit():
            orden = int(val_orden)
            
        with sqlite3.connect(self.db_name) as conn:
            c = conn.cursor()
            try:
                if cat_nueva != cat_original:
                    c.execute("SELECT COUNT(*) FROM Categorias WHERE nombre = ?", (cat_nueva,))
                    if c.fetchone()[0] > 0:
                        msg.showwarning("Error", f"La categoría '{cat_nueva}' ya existe.")
                        return
                    c.execute("INSERT INTO Categorias (nombre, orden) VALUES (?, ?)", (cat_nueva, orden))
                    c.execute("UPDATE Productos SET categoria = ? WHERE categoria = ?", (cat_nueva, cat_original))
                    c.execute("DELETE FROM Categorias WHERE nombre = ?", (cat_original,))
                else:
                    c.execute("UPDATE Categorias SET orden = ? WHERE nombre = ?", (orden, cat_original))
                conn.commit()
                msg.showinfo("Éxito", "Categoría actualizada correctamente.")
                self.refrescar_todo_el_sistema()
                self.combo_admin_cat_modify.set(cat_nueva)
                self.cargar_datos_categoria_form(cat_nueva)
            except Exception as e:
                msg.showwarning("Error", f"Ocurrió un error al actualizar: {str(e)}")

    def crud_eliminar_categoria(self):
        cat = self.combo_admin_cat_modify.get()
        if not cat:
            return
            
        if msg.askyesno("Confirmar", f"¿Seguro que deseas eliminar la categoría '{cat}'?\nEsto también eliminará TODOS los productos asociados a ella."):
            with sqlite3.connect(self.db_name) as conn:
                c = conn.cursor()
                c.execute("DELETE FROM Categorias WHERE nombre = ?", (cat,))
                c.execute("DELETE FROM Productos WHERE categoria = ?", (cat,))
                conn.commit()
            msg.showinfo("Éxito", f"Categoría '{cat}' y sus productos eliminados.")
            self.refrescar_todo_el_sistema()

    def actualizar_combo_admin_items(self, categoria):
        items = list(self.db_productos.get(categoria, {}).keys())
        self.combo_admin_item.configure(values=items)
        if items:
            self.combo_admin_item.set(items[0])
            self.cargar_datos_producto_form(items[0])
        else:
            self.combo_admin_item.set("")
            self.entry_admin_prod_nom.delete(0, "end")
            self.entry_admin_prod_prec.delete(0, "end")

    def cargar_datos_producto_form(self, item):
        cat = self.combo_admin_cat.get()
        if cat in self.db_productos and item in self.db_productos[cat]:
            precio = self.db_productos[cat][item]
            self.entry_admin_prod_nom.delete(0, "end")
            self.entry_admin_prod_nom.insert(0, item)
            self.entry_admin_prod_prec.delete(0, "end")
            self.entry_admin_prod_prec.insert(0, str(precio))

    def crud_crear_producto(self):
        cat = self.combo_crear_prod_cat.get()
        nom = self.entry_crear_prod_nom.get().strip()
        if not nom:
            msg.showwarning("Error", "El nombre del producto no puede estar vacío.")
            return
            
        # Evitar duplicados
        if nom in self.db_productos.get(cat, {}):
            msg.showwarning("Error", f"El producto '{nom}' ya existe en la categoría '{cat}'.")
            return
            
        try:
            prec = float(self.entry_crear_prod_prec.get())
            with sqlite3.connect(self.db_name) as conn:
                conn.cursor().execute("INSERT INTO Productos (categoria, nombre, precio) VALUES (?, ?, ?)", (cat, nom, prec))
                conn.commit()
            msg.showinfo("Éxito", f"Producto '{nom}' creado en {cat}.")
            self.entry_crear_prod_nom.delete(0, "end")
            self.entry_crear_prod_prec.delete(0, "end")
            self.refrescar_todo_el_sistema()
        except ValueError:
            msg.showwarning("Error", "El precio debe ser un número válido.")

    def crud_actualizar_producto(self):
        cat = self.combo_admin_cat.get()
        nom_original = self.combo_admin_item.get()
        if not nom_original:
            return
        nom_nuevo = self.entry_admin_prod_nom.get().strip()
        if not nom_nuevo:
            msg.showwarning("Error", "El nombre del producto no puede estar vacío.")
            return
            
        # Evitar duplicar
        if nom_nuevo != nom_original and nom_nuevo in self.db_productos.get(cat, {}):
            msg.showwarning("Error", f"Ya existe otro producto llamado '{nom_nuevo}' en la categoría '{cat}'.")
            return
            
        try:
            prec_nuevo = float(self.entry_admin_prod_prec.get())
            with sqlite3.connect(self.db_name) as conn:
                conn.cursor().execute("UPDATE Productos SET nombre=?, precio=? WHERE categoria=? AND nombre=?", (nom_nuevo, prec_nuevo, cat, nom_original))
                conn.commit()
            msg.showinfo("Éxito", "Producto actualizado correctamente.")
            self.refrescar_todo_el_sistema()
            self.combo_admin_item.set(nom_nuevo)
            self.cargar_datos_producto_form(nom_nuevo)
        except ValueError:
            msg.showwarning("Error", "El precio debe ser un número válido.")

    def crud_eliminar_producto(self):
        cat = self.combo_admin_cat.get()
        nom = self.combo_admin_item.get()
        if not nom: return
        
        if msg.askyesno("Confirmar", f"¿Seguro que deseas eliminar '{nom}'?"):
            with sqlite3.connect(self.db_name) as conn:
                conn.cursor().execute("DELETE FROM Productos WHERE categoria=? AND nombre=?", (cat, nom))
                conn.commit()
            msg.showinfo("Éxito", "Producto eliminado.")
            self.refrescar_todo_el_sistema()

    # --- LÓGICA CRUD MANO DE OBRA ---
    def cargar_datos_obra_form(self, nombre):
        if not nombre:
            nombre = self.combo_admin_obra.get()
        if nombre in self.db_mano_obra:
            porcentaje = self.db_mano_obra[nombre]
            self.entry_admin_obra_nom.delete(0, "end")
            self.entry_admin_obra_nom.insert(0, nombre)
            self.entry_admin_obra_porc.delete(0, "end")
            self.entry_admin_obra_porc.insert(0, f"{porcentaje:.1f}")

    def crud_crear_obra(self):
        nom = self.entry_crear_obra_nom.get().strip()
        if not nom:
            msg.showwarning("Error", "El nombre de la dificultad no puede estar vacío.")
            return
        if nom in self.db_mano_obra:
            msg.showwarning("Error", f"La dificultad '{nom}' ya existe.")
            return
        try:
            porc = float(self.entry_crear_obra_porc.get())
            with sqlite3.connect(self.db_name) as conn:
                conn.cursor().execute("INSERT INTO Mano_Obra (nombre, porcentaje) VALUES (?, ?)", (nom, porc))
                conn.commit()
            msg.showinfo("Éxito", f"Dificultad '{nom}' con {porc}% creada correctamente.")
            self.entry_crear_obra_nom.delete(0, "end")
            self.entry_crear_obra_porc.delete(0, "end")
            self.refrescar_todo_el_sistema()
        except ValueError:
            msg.showwarning("Error", "El porcentaje debe ser un número válido.")

    def crud_actualizar_obra(self):
        nom_original = self.combo_admin_obra.get()
        if not nom_original:
            return
        nom_nuevo = self.entry_admin_obra_nom.get().strip()
        if not nom_nuevo:
            msg.showwarning("Error", "El nombre de la dificultad no puede estar vacío.")
            return
        try:
            porc_nuevo = float(self.entry_admin_obra_porc.get())
            with sqlite3.connect(self.db_name) as conn:
                conn.cursor().execute("UPDATE Mano_Obra SET nombre=?, porcentaje=? WHERE nombre=?", (nom_nuevo, porc_nuevo, nom_original))
                conn.commit()
            msg.showinfo("Éxito", "Dificultad actualizada correctamente.")
            self.refrescar_todo_el_sistema()
            self.combo_admin_obra.set(nom_nuevo)
            self.cargar_datos_obra_form(nom_nuevo)
        except ValueError:
            msg.showwarning("Error", "El porcentaje debe ser un número válido.")

    def crud_eliminar_obra(self):
        nom = self.combo_admin_obra.get()
        if not nom:
            return
        if msg.askyesno("Confirmar", f"¿Seguro que deseas eliminar la dificultad '{nom}'?"):
            with sqlite3.connect(self.db_name) as conn:
                conn.cursor().execute("DELETE FROM Mano_Obra WHERE nombre=?", (nom,))
                conn.commit()
            msg.showinfo("Éxito", "Dificultad de mano de obra eliminada.")
            self.refrescar_todo_el_sistema()

if __name__ == "__main__":
    app = FloreriaApp()
    app.mainloop()