import sqlite3

def seed():
    db_name = "floreria_v3.db"
    conn = sqlite3.connect(db_name)
    c = conn.cursor()
    
    # Limpiamos y recreamos las tablas
    c.execute('DROP TABLE IF EXISTS Categorias')
    c.execute('DROP TABLE IF EXISTS Productos')
    c.execute('DROP TABLE IF EXISTS Mano_Obra')
    
    c.execute('CREATE TABLE Categorias (nombre TEXT PRIMARY KEY, orden INTEGER DEFAULT 0)')
    c.execute('CREATE TABLE Productos (id INTEGER PRIMARY KEY AUTOINCREMENT, categoria TEXT, nombre TEXT, precio REAL)')
    c.execute('CREATE TABLE Mano_Obra (nombre TEXT PRIMARY KEY, porcentaje REAL)')
    
    # 1. Categorías del archivo con prioridad de orden
    categorias = [
        ("Flores principales", 10),
        ("Flores de relleno y follajes", 20),
        ("Materiales", 30)
    ]
    c.executemany("INSERT INTO Categorias (nombre, orden) VALUES (?, ?)", categorias)
    
    # 2. Productos y precios exactos del archivo PreciosFloreria.txt
    productos = [
        # Flores principales
        ("Flores principales", "🌹 Rosa", 20.0),
        ("Flores principales", "🌼 Gerbera", 28.0),
        ("Flores principales", "🌻 Girasol", 45.0),
        ("Flores principales", "🤍 Lily", 45.0),
        ("Flores principales", "🌺 Acapulco", 75.0),
        ("Flores principales", "🌸 Rose Lily", 80.0),
        ("Flores principales", "🌷 Tulipán", 95.0),
        ("Flores principales", "🌹 Clavel", 13.0),
        ("Flores principales", "💙 Hortensia (manojo)", 70.0),
        ("Flores principales", "💙 Hortensia (vara)", 120.0),
        ("Flores principales", "🌸 Roxana", 18.0),
        ("Flores principales", "🌹 Rosa inglesa", 90.0),
        ("Flores principales", "🌹 Mini rosa", 27.0),
        ("Flores principales", "🌸 Alelí", 22.0),
        
        # Flores de relleno y follajes
        ("Flores de relleno y follajes", "Astromelia (varita)", 12.0),
        ("Flores de relleno y follajes", "Solidago (varita)", 7.0),
        ("Flores de relleno y follajes", "Leticia (varita)", 7.0),
        ("Flores de relleno y follajes", "Margarita (varita)", 10.0),
        ("Flores de relleno y follajes", "Dólar (varita)", 7.0),
        ("Flores de relleno y follajes", "Moneda (varita)", 7.0),
        ("Flores de relleno y follajes", "Lever (varita)", 10.0),
        ("Flores de relleno y follajes", "Clavo (varita)", 10.0),
        ("Flores de relleno y follajes", "Perrito (varita)", 27.0),
        ("Flores de relleno y follajes", "Nube (montoncito)", 3.0),
        
        # Materiales
        ("Materiales", "Papel para ramo (pliego)", 25.0),
        ("Materiales", "Oasis (espuma floral)", 30.0),
        ("Materiales", "Base sencilla", 40.0),
        ("Materiales", "Base grande", 300.0), # Rango $200-400
        ("Materiales", "Base para corona", 325.0), # Rango $150-500
        ("Materiales", "Mariposa decorativa", 30.0),
        ("Materiales", "Alfiler de diamante", 15.0),
        ("Materiales", "Listón (metro)", 10.0),
        ("Materiales", "Porta tarjeta", 5.0),
        ("Materiales", "Cinta de filamentos", 15.0) # Rango $15-20
    ]
    c.executemany("INSERT INTO Productos (categoria, nombre, precio) VALUES (?, ?, ?)", productos)
    
    # 3. Mano de Obra (porcentajes de dificultad sugeridos en el archivo)
    mano_obra = [
        ("Ramos pequeños", 15.0),
        ("Ramos grandes", 50.0),
        ("Ramos XV años / Novias / Pedidas", 100.0),
        ("Eventos", 120.0)
    ]
    c.executemany("INSERT INTO Mano_Obra (nombre, porcentaje) VALUES (?, ?)", mano_obra)
    
    conn.commit()
    conn.close()
    print("Database floreria_v3.db seeded successfully with PreciosFloreria.txt data!")

if __name__ == "__main__":
    seed()
