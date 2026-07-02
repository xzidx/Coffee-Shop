from database import init_db, get_connection

def seed_database():
    init_db()
    conn = get_connection()
    cursor = conn.cursor()
    if cursor.execute("SELECT COUNT(*) as cnt FROM categories").fetchone()['cnt'] > 0:
        conn.close()
        return
    print("Seeding database with default coffee shop menu items...")
    categories = ["☕ Hot Coffee", "🧊 Iced Coffee", "🍵 Tea & Refreshers", "🥐 Bakery & Snacks"]
    cat_ids = {}
    for cat in categories:
        cursor.execute("INSERT INTO categories (name) VALUES (?)", (cat,))
        cat_ids[cat] = cursor.lastrowid
    menu_data = [
        (cat_ids["☕ Hot Coffee"], "Espresso Single", 1.50, "Rich and intense shot"),
        (cat_ids["☕ Hot Coffee"], "Hot Americano", 2.00, "Classic smooth espresso over hot water"),
        (cat_ids["☕ Hot Coffee"], "Hot Cafe Latte", 2.50, "Creamy steamed milk over bold espresso"),
        (cat_ids["☕ Hot Coffee"], "Caramel Macchiato", 3.00, "Steamed milk, espresso, and caramel swirl"),
        (cat_ids["🧊 Iced Coffee"], "Iced Americano", 2.25, "Chilled espresso over crisp ice"),
        (cat_ids["🧊 Iced Coffee"], "Iced Cafe Latte", 2.75, "Bold espresso and fresh cold milk over ice"),
        (cat_ids["🧊 Iced Coffee"], "Iced Caramel Macchiato", 3.25, "Layered cold espresso, milk, vanilla & caramel"),
        (cat_ids["🍵 Tea & Refreshers"], "Iced Matcha Green Tea Latte", 3.00, "Premium ceremonial matcha"),
        (cat_ids["🍵 Tea & Refreshers"], "Thai Iced Tea", 2.50, "Spiced aromatic tea sweetened with condensed milk"),
        (cat_ids["🥐 Bakery & Snacks"], "Butter Croissant", 2.25, "Flaky and buttery freshly baked French croissant"),
        (cat_ids["🥐 Bakery & Snacks"], "Pain au Chocolat", 2.50, "Warm flaky croissant rolled with dark chocolate"),
    ]
    for item in menu_data:
        cursor.execute("INSERT INTO menu_items (category_id, name, price, description, is_available) VALUES (?, ?, ?, ?, 1)", item)
    conn.commit()
    conn.close()
    print("Database seeding complete! ☕✨")

if __name__ == "__main__":
    seed_database()
