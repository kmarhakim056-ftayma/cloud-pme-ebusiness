import os, sqlite3
from flask import Flask, jsonify, request

app = Flask(__name__)
DB = os.getenv("DB_PATH", "/data/catalogue.db")

def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS products(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT, price REAL, stock INTEGER)""")
        if c.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
            c.executemany("INSERT INTO products(name,price,stock) VALUES(?,?,?)", [
                ("Savon à l'huile d'olive", 8.5, 100),
                ("Huile essentielle de lavande", 25.0, 50),
                ("Crème au beurre de karité", 18.0, 70)])

@app.get("/health")
def health():
    return jsonify(status="ok")

@app.get("/products")
def list_products():
    rows = db().execute("SELECT * FROM products").fetchall()
    return jsonify([dict(r) for r in rows])

@app.get("/products/<int:pid>")
def get_product(pid):
    r = db().execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
    return (jsonify(dict(r)), 200) if r else (jsonify(error="Produit introuvable"), 404)

@app.post("/products")
def add_product():
    d = request.get_json()
    with db() as c:
        cur = c.execute("INSERT INTO products(name,price,stock) VALUES(?,?,?)",
                        (d["name"], d["price"], d.get("stock", 0)))
    return jsonify(id=cur.lastrowid), 201

init()
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)