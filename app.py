from flask import Flask, render_template, request, jsonify
import sqlite3
import os
import secrets
from pathlib import Path

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", secrets.token_hex(32))
DB = Path(__file__).parent / "instance" / "shop.db"


def db():
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    con = db()
    con.execute("""CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, price REAL NOT NULL, emoji TEXT NOT NULL,
        description TEXT NOT NULL, stock INTEGER NOT NULL DEFAULT 10,
        category TEXT NOT NULL DEFAULT 'Desi Favorites'
    )""")
    con.execute("""CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_name TEXT NOT NULL, email TEXT NOT NULL,
        address TEXT NOT NULL, total REAL NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""")
    con.execute("""CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER,
        product_id INTEGER, name TEXT, price REAL, qty INTEGER
    )""")
    # Upgrade older databases that do not have category.
    columns = [r[1] for r in con.execute("PRAGMA table_info(products)").fetchall()]
    if "category" not in columns:
        con.execute("ALTER TABLE products ADD COLUMN category TEXT NOT NULL DEFAULT 'Desi Favorites'")

    if con.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
        items = [
            ("Chicken Karahi", 1299, "🍗", "Dhabba-style chicken karahi with tomatoes, ginger and green chillies.", 20, "Karahi"),
            ("Mutton Karahi", 1899, "🥘", "Tender mutton cooked in our signature desi masala.", 15, "Karahi"),
            ("Chicken Biryani", 499, "🍚", "Aromatic basmati rice, juicy chicken and fragrant spices.", 30, "Rice & Biryani"),
            ("Beef Pulao", 599, "🍛", "Traditional yakhni pulao with tender beef and whole spices.", 18, "Rice & Biryani"),
            ("Seekh Kabab", 699, "🍢", "Smoky minced-meat seekh kababs grilled over high heat.", 25, "BBQ"),
            ("Chicken Tikka", 749, "🔥", "Char-grilled chicken tikka marinated in our house spices.", 22, "BBQ"),
            ("Garlic Naan", 149, "🫓", "Fresh tandoori naan brushed with garlic butter.", 40, "Tandoor"),
            ("Cheese Naan", 249, "🧀", "Soft tandoori naan stuffed with creamy cheese.", 25, "Tandoor"),
            ("Daal Mash", 399, "🍲", "Slow-cooked creamy daal finished with a sizzling tarka.", 20, "Desi Favorites"),
            ("Chana Chaat", 299, "🥗", "Tangy chickpeas, potatoes, chutneys and fresh herbs.", 20, "Desi Favorites"),
            ("Fresh Lassi", 199, "🥛", "Thick chilled lassi, lightly sweetened and refreshing.", 35, "Drinks"),
            ("Doodh Patti Chai", 149, "☕", "Strong desi tea brewed with milk and cardamom.", 50, "Drinks"),
        ]
        con.executemany("""INSERT INTO products
            (name, price, emoji, description, stock, category)
            VALUES (?, ?, ?, ?, ?, ?)""", items)
    con.commit()
    con.close()


@app.get("/")
def home():
    con = db()
    rows = con.execute("SELECT * FROM products ORDER BY id").fetchall()
    products = [dict(row) for row in rows]
    con.close()
    return render_template("index.html", products=products)


@app.post("/api/order")
def order():
    data = request.get_json(silent=True) or {}
    customer = data.get("customer", {})
    items = data.get("items", [])
    if not customer.get("name") or not customer.get("email") or not customer.get("address") or not items:
        return jsonify(error="Name, email, address and cart are required."), 400

    con = db()
    total = 0
    verified = []
    try:
        for x in items:
            product_id = x.get("id")
            try:
                qty = int(x.get("qty", 0))
            except (TypeError, ValueError):
                return jsonify(error="Invalid quantity."), 400
            product = con.execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()
            if not product or qty < 1 or qty > product["stock"]:
                return jsonify(error="Invalid product or quantity."), 400
            total += product["price"] * qty
            verified.append((product, qty))

        cur = con.execute("""INSERT INTO orders
            (customer_name, email, address, total) VALUES (?, ?, ?, ?)""",
            (customer["name"], customer["email"], customer["address"], total))
        order_id = cur.lastrowid
        for product, qty in verified:
            con.execute("""INSERT INTO order_items
                (order_id, product_id, name, price, qty)
                VALUES (?, ?, ?, ?, ?)""",
                (order_id, product["id"], product["name"], product["price"], qty))
            con.execute("UPDATE products SET stock = stock - ? WHERE id = ?", (qty, product["id"]))
        con.commit()
        return jsonify(success=True, order_id=order_id, total=round(total, 2))
    finally:
        con.close()


@app.get("/admin")
def admin():
    con = db()
    orders = [dict(row) for row in con.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()]
    products = [dict(row) for row in con.execute("SELECT * FROM products ORDER BY id").fetchall()]
    con.close()
    return render_template("admin.html", orders=orders, products=products)


init_db()

if __name__ == "__main__":
    app.run(debug=True, port=5001)
