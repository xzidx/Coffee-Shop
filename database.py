import sqlite3
from datetime import datetime
from config import DB_PATH

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS categories (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL)")
    cursor.execute("CREATE TABLE IF NOT EXISTS menu_items (id INTEGER PRIMARY KEY AUTOINCREMENT, category_id INTEGER NOT NULL, name TEXT NOT NULL, price REAL NOT NULL, description TEXT, is_available BOOLEAN DEFAULT 1, FOREIGN KEY (category_id) REFERENCES categories (id))")
    cursor.execute("CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, username TEXT, full_name TEXT, order_type TEXT NOT NULL, table_number TEXT, notes TEXT, total_amount REAL NOT NULL, payment_method TEXT NOT NULL, status TEXT DEFAULT 'pending', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
    cursor.execute("CREATE TABLE IF NOT EXISTS order_items (id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER NOT NULL, item_id INTEGER, item_name TEXT NOT NULL, quantity INTEGER NOT NULL, unit_price REAL NOT NULL, FOREIGN KEY (order_id) REFERENCES orders (id))")
    conn.commit()
    conn.close()

def get_categories():
    conn = get_connection()
    rows = conn.cursor().execute("SELECT * FROM categories ORDER BY id ASC").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_menu_items(category_id=None, available_only=True):
    conn = get_connection()
    query = "SELECT m.*, c.name as category_name FROM menu_items m JOIN categories c ON m.category_id = c.id WHERE 1=1"
    params = []
    if category_id is not None:
        query += " AND m.category_id = ?"
        params.append(category_id)
    if available_only:
        query += " AND m.is_available = 1"
    rows = conn.cursor().execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_menu_item(item_id):
    conn = get_connection()
    row = conn.cursor().execute("SELECT * FROM menu_items WHERE id = ?", (item_id,)).fetchone()
    conn.close()
    return dict(row) if row else None

def toggle_item_availability(item_id):
    conn = get_connection()
    conn.cursor().execute("UPDATE menu_items SET is_available = NOT is_available WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()

def create_order(user_id, username, full_name, order_type, table_number, notes, total_amount, payment_method, cart_items):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO orders (user_id, username, full_name, order_type, table_number, notes, total_amount, payment_method, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending')", (user_id, username, full_name, order_type, table_number, notes, total_amount, payment_method))
    order_id = cursor.lastrowid
    for item in cart_items:
        cursor.execute("INSERT INTO order_items (order_id, item_id, item_name, quantity, unit_price) VALUES (?, ?, ?, ?, ?)", (order_id, item['id'], item['name'], item['quantity'], item['price']))
    conn.commit()
    conn.close()
    return order_id

def get_order(order_id):
    conn = get_connection()
    row = conn.cursor().execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    conn.close()
    return dict(row) if row else None

def get_order_items(order_id):
    conn = get_connection()
    rows = conn.cursor().execute("SELECT * FROM order_items WHERE order_id = ?", (order_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def update_order_status(order_id, status):
    conn = get_connection()
    conn.cursor().execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
    conn.commit()
    conn.close()

def get_orders_by_status(status=None, limit=15):
    conn = get_connection()
    if status:
        rows = conn.cursor().execute("SELECT * FROM orders WHERE status = ? ORDER BY id DESC LIMIT ?", (status, limit)).fetchall()
    else:
        rows = conn.cursor().execute("SELECT * FROM orders ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_daily_summary():
    conn = get_connection()
    today = datetime.now().strftime("%Y-%m-%d")
    row = conn.cursor().execute("SELECT COUNT(*) as total_orders, COALESCE(SUM(total_amount), 0.0) as total_revenue FROM orders WHERE date(created_at) = ? AND status != 'cancelled'", (today,)).fetchone()
    conn.close()
    return dict(row) if row else {"total_orders": 0, "total_revenue": 0.0}
