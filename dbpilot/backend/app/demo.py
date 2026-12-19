"""Realistic e-commerce demo database (8 related tables), deterministic via seed."""
import random
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

SCHEMA = """
CREATE TABLE categories (category_id INTEGER PRIMARY KEY, name TEXT NOT NULL, parent_id INTEGER REFERENCES categories(category_id));
CREATE TABLE products (product_id INTEGER PRIMARY KEY, category_id INTEGER NOT NULL REFERENCES categories(category_id), name TEXT NOT NULL,
  brand TEXT, price REAL NOT NULL, cost REAL NOT NULL, stock INTEGER NOT NULL, created_at TEXT);
CREATE TABLE customers (customer_id INTEGER PRIMARY KEY, first_name TEXT NOT NULL, last_name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
  signup_date TEXT NOT NULL, segment TEXT NOT NULL, marketing_opt_in INTEGER NOT NULL);
CREATE TABLE addresses (address_id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(customer_id), city TEXT, state TEXT, country TEXT, is_default INTEGER);
CREATE TABLE orders (order_id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(customer_id), address_id INTEGER REFERENCES addresses(address_id),
  order_date TEXT NOT NULL, status TEXT NOT NULL, shipping_cost REAL NOT NULL, discount REAL NOT NULL DEFAULT 0, channel TEXT);
CREATE TABLE order_items (item_id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(order_id), product_id INTEGER NOT NULL REFERENCES products(product_id),
  quantity INTEGER NOT NULL, unit_price REAL NOT NULL);
CREATE TABLE payments (payment_id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(order_id), method TEXT NOT NULL, amount REAL NOT NULL, status TEXT NOT NULL, paid_at TEXT);
CREATE TABLE reviews (review_id INTEGER PRIMARY KEY, product_id INTEGER NOT NULL REFERENCES products(product_id), customer_id INTEGER NOT NULL REFERENCES customers(customer_id),
  rating INTEGER NOT NULL, comment TEXT, created_at TEXT);
CREATE INDEX idx_orders_customer ON orders(customer_id); CREATE INDEX idx_items_order ON order_items(order_id); CREATE INDEX idx_items_product ON order_items(product_id);
"""

CATS = {"Electronics": ["Laptops", "Phones", "Audio"], "Home & Kitchen": ["Cookware", "Furniture"], "Fashion": ["Shoes", "Apparel"],
        "Sports": ["Fitness", "Outdoor"], "Books": ["Fiction", "Technical"]}
PRODUCTS = {"Laptops": ["UltraBook 14", "ProBook 16", "Gamer X15", "Student Lite"], "Phones": ["Nova S", "Nova Pro", "Pixelon 9", "Budget One"],
            "Audio": ["AirBuds Pro", "Studio Headphones", "Bass Speaker"], "Cookware": ["Chef Pan Set", "Air Fryer 5L", "Blender Max", "Knife Set"],
            "Furniture": ["Ergo Chair", "Standing Desk", "Bookshelf"], "Shoes": ["Trail Runner", "Court Classic", "Urban Boot"],
            "Apparel": ["Merino Hoodie", "Denim Jacket", "Rain Shell"], "Fitness": ["Yoga Mat", "Adjustable Dumbbells", "Resistance Bands"],
            "Outdoor": ["2P Tent", "Hiking Pack 40L", "Trekking Poles"], "Fiction": ["The Last Orbit", "Paper Cities"], "Technical": ["SQL in Depth", "Distributed Systems 101", "Practical ML"]}
BASE_PRICE = {"Laptops": 900, "Phones": 600, "Audio": 120, "Cookware": 70, "Furniture": 220, "Shoes": 85, "Apparel": 60, "Fitness": 35, "Outdoor": 110, "Fiction": 15, "Technical": 45}
BRANDS = ["Acme", "Northwind", "Zenith", "Vertex", "Orbit", "Kestrel"]
FIRST = "Ava Liam Noah Emma Olivia Sofia Ethan Mia Lucas Zara Omar Aisha Hassan Fatima Ali Sara Ravi Priya Chen Mei Yuki Hiro Diego Lucia Ivan Nina".split()
LAST = "Khan Smith Garcia Ahmed Patel Nguyen Kim Silva Rossi Müller Ivanov Tanaka Brown Lopez Hussain Ali Wang Jones Cohen Dubois".split()
CITIES = [("Lahore", "Punjab", "Pakistan"), ("Karachi", "Sindh", "Pakistan"), ("Islamabad", "ICT", "Pakistan"), ("Dubai", "Dubai", "UAE"),
          ("London", "England", "UK"), ("Manchester", "England", "UK"), ("New York", "NY", "USA"), ("Austin", "TX", "USA"), ("Toronto", "ON", "Canada"), ("Berlin", "BE", "Germany")]
COMMENTS = ["Great value", "Works as expected", "Stopped working after a month", "Excellent quality", "Not worth the price", "Fast delivery, happy", "Okay, nothing special", "Would buy again", "Packaging was damaged", "Exceeded expectations"]


def build_demo_db(path: Path, seed: int = 42) -> None:
    if path.exists():
        path.unlink()
    r = random.Random(seed)
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    cat_id, cat_ids, cid = {}, [], 0
    for parent, subs in CATS.items():
        cid += 1; pid = cid
        con.execute("INSERT INTO categories VALUES (?,?,NULL)", (pid, parent))
        for s in subs:
            cid += 1; cat_id[s] = cid
            con.execute("INSERT INTO categories VALUES (?,?,?)", (cid, s, pid))
    prods, pid = [], 0
    for sub, names in PRODUCTS.items():
        for n in names:
            pid += 1
            price = round(BASE_PRICE[sub] * r.uniform(0.6, 1.6), 2)
            prods.append((pid, price))
            con.execute("INSERT INTO products VALUES (?,?,?,?,?,?,?,?)", (pid, cat_id[sub], n, r.choice(BRANDS), price, round(price * r.uniform(0.45, 0.8), 2), r.randint(0, 300), "2023-01-15"))
    today = date(2026, 11, 30)
    custs = []
    for i in range(1, 251):
        d = today - timedelta(days=r.randint(30, 900))
        fn, ln = r.choice(FIRST), r.choice(LAST)
        con.execute("INSERT INTO customers VALUES (?,?,?,?,?,?,?)", (i, fn, ln, f"{fn.lower()}.{ln.lower()}{i}@example.com", d.isoformat(), r.choices(["Consumer", "Premium", "Business"], [70, 20, 10])[0], r.randint(0, 1)))
        custs.append((i, d))
    addr = {}
    aid = 0
    for i, _ in custs:
        for k in range(r.choice([1, 1, 2])):
            aid += 1; c = r.choice(CITIES)
            addr.setdefault(i, []).append(aid)
            con.execute("INSERT INTO addresses VALUES (?,?,?,?,?,?)", (aid, i, *c, 1 if k == 0 else 0))
    oid = iid = payid = rid = 0
    for _ in range(1800):
        cu, signup = r.choice(custs)
        od = signup + timedelta(days=r.randint(0, max(1, (today - signup).days)))
        od_dt = datetime.combine(od, datetime.min.time()) + timedelta(hours=r.randint(7, 23), minutes=r.randint(0, 59))
        status = r.choices(["delivered", "shipped", "processing", "cancelled", "refunded"], [72, 8, 6, 8, 6])[0]
        if (today - od).days > 20 and status in ("shipped", "processing"):
            status = "delivered"
        oid += 1
        disc = r.choice([0, 0, 0, 5, 10, 15])
        con.execute("INSERT INTO orders VALUES (?,?,?,?,?,?,?,?)", (oid, cu, r.choice(addr[cu]), od_dt.isoformat(sep=" "), status, r.choice([0, 4.99, 9.99]), disc, r.choice(["web", "mobile", "marketplace"])))
        total = 0
        for p, price in r.sample(prods, r.choice([1, 1, 2, 2, 3, 4])):
            q = r.choice([1, 1, 1, 2, 3]); iid += 1; total += q * price
            con.execute("INSERT INTO order_items VALUES (?,?,?,?,?)", (iid, oid, p, q, price))
        payid += 1
        pst = {"cancelled": "failed", "refunded": "refunded", "processing": "pending"}.get(status, "paid")
        con.execute("INSERT INTO payments VALUES (?,?,?,?,?,?)", (payid, oid, r.choice(["card", "card", "paypal", "bank_transfer", "cod"]), round(total * (1 - disc / 100), 2), pst, od_dt.isoformat(sep=" ") if pst == "paid" else None))
    for _ in range(700):
        rid += 1
        p, _price = r.choice(prods)
        con.execute("INSERT INTO reviews VALUES (?,?,?,?,?,?)", (rid, p, r.randint(1, 250), r.choices([1, 2, 3, 4, 5], [6, 8, 16, 32, 38])[0], r.choice(COMMENTS), (today - timedelta(days=r.randint(0, 600))).isoformat()))
    con.commit(); con.close()
