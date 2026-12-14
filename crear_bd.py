import sqlite3

def crear_base_datos():
    # 1. Conectar a la base de datos (el archivo se crea automáticamente en tu carpeta)
    conexion = sqlite3.connect('floreria.db')
    cursor = conexion.cursor()

    # 2. Construcción de la tabla de Flores Principales
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Flores_Principales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            costo REAL NOT NULL
        )
    ''')

    # 3. Construcción de la tabla de Follajes y Rellenos
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Follajes_Rellenos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            costo REAL NOT NULL
        )
    ''')

    # 4. Construcción de la tabla de Materiales (con tipo de cobro)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Materiales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            costo_base REAL NOT NULL,
            tipo_cobro TEXT NOT NULL
        )
    ''')

    # 5. Construcción de la tabla de Mano de Obra (márgenes de ganancia)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Mano_Obra (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            categoria TEXT NOT NULL,
            porcentaje_min REAL NOT NULL,
            porcentaje_max REAL NOT NULL
        )
    ''')

    # --- LIMPIEZA PREVIA ---
    # Esto borra los datos viejos si corres el script por accidente más de una vez, 
    # evitando que se te dupliquen los precios en la base de datos.
    cursor.execute('DELETE FROM Flores_Principales')
    cursor.execute('DELETE FROM Follajes_Rellenos')
    cursor.execute('DELETE FROM Materiales')
    cursor.execute('DELETE FROM Mano_Obra')

    # --- VACIADO DE DATOS (INSERTS) ---
    
    # Inventario de Flores
    flores = [
        ('Rosa', 20.0), ('Gerbera', 28.0), ('Girasol', 45.0),
        ('Lily', 45.0), ('Acapulco', 75.0), ('Rose Lily', 80.0),
        ('Tulipán', 95.0), ('Clavel', 13.0), ('Hortensia (manojo)', 70.0),
        ('Hortensia (vara)', 120.0), ('Roxana', 18.0), ('Rosa inglesa', 90.0),
        ('Mini rosa', 27.0), ('Alelí', 22.0)
    ]
    cursor.executemany('INSERT INTO Flores_Principales (nombre, costo) VALUES (?, ?)', flores)

    # Inventario de Follajes
    follajes = [
        ('Astromelia (varita)', 12.0), ('Solidago (varita)', 7.0),
        ('Leticia (varita)', 7.0), ('Margarita (varita)', 10.0),
        ('Dólar (varita)', 7.0), ('Moneda (varita)', 7.0),
        ('Lever (varita)', 10.0), ('Clavo (varita)', 10.0),
        ('Perrito (varita)', 27.0), ('Nube (montoncito)', 3.0)
    ]
    cursor.executemany('INSERT INTO Follajes_Rellenos (nombre, costo) VALUES (?, ?)', follajes)

    # Inventario de Materiales Extra (Se define si es un costo "Fijo" o "Variable")
    materiales = [
        ('Papel para ramo (pliego)', 25.0, 'Fijo'),
        ('Oasis (espuma floral)', 30.0, 'Fijo'),
        ('Base sencilla', 40.0, 'Fijo'),
        ('Base grande', 200.0, 'Variable'), 
        ('Base para corona', 150.0, 'Variable'),
        ('Mariposa decorativa', 30.0, 'Fijo'),
        ('Alfiler de diamante', 15.0, 'Fijo'),
        ('Listón (metro)', 10.0, 'Variable'),
        ('Porta tarjeta', 5.0, 'Fijo'),
        ('Cinta de filamentos', 15.0, 'Variable')
    ]
    cursor.executemany('INSERT INTO Materiales (nombre, costo_base, tipo_cobro) VALUES (?, ?, ?)', materiales)

    # Márgenes de Mano de Obra
    mano_obra = [
        ('Ramos pequeños', 10.0, 15.0),
        ('Ramos grandes', 35.0, 50.0),
        ('Ramos XV años, novias o pedidas', 75.0, 100.0),
        ('Eventos', 120.0, 120.0)
    ]
    cursor.executemany('INSERT INTO Mano_Obra (categoria, porcentaje_min, porcentaje_max) VALUES (?, ?, ?)', mano_obra)

    # Guardar los cambios y cerrar la conexión
    conexion.commit()
    conexion.close()
    
    print("¡Listo! El archivo 'floreria.db' ha sido creado y rellenado con éxito.")

if __name__ == '__main__':
    crear_base_datos()
    