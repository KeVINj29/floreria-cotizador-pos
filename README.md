# Cotizador POS para Florería (Python + CustomTkinter + SQLite)

Aplicación de escritorio en **Python 3.13**, **CustomTkinter** y **SQLite3** para cotización rápida de arreglos florales en mostrador, cálculo automático de porcentajes de mano de obra y administración CRUD de inventario.

## Funcionalidades
- **Punto de Venta / Cotizador:** Selectores dinámicos en cascada por categoría, ticket virtual con ajuste de cantidades, cálculo de subtotal, porcentaje de mano de obra y total en vivo.
- **Panel de Administración (CRUD):** Alta, edición y eliminación de categorías, productos/insumos y tarifas de mano de obra con refresco inmediato en memoria.
- **Persistencia local e instalador:** Base de datos SQLite en `%APPDATA%/FloreriaApp`, empaquetado con **PyInstaller** (`app.spec`) e instalador para Windows con **Inno Setup** (`floreria.iss`).

## Ejecución en desarrollo
```bash
python -m venv .venv
.venv\Scripts\activate
pip install customtkinter
python seed_db.py
python app.py
```
