import csv
import os
from pathlib import Path

import psycopg
from flask import Flask, abort, redirect, render_template, request, url_for
from psycopg.rows import dict_row
from waitress import serve


app = Flask(__name__)
MENU_FILE = Path(__file__).with_name("menu.csv")


def connect():
    return psycopg.connect(
        host=os.environ.get("DB_HOST", "127.0.0.1"),
        dbname=os.environ.get("DB_NAME", "chai_stall"),
        user=os.environ.get("DB_USER", "chai"),
        password=os.environ["DB_PASSWORD"],
        connect_timeout=5,
        row_factory=dict_row,
    )


def init_db():
    with connect() as db, MENU_FILE.open(encoding="utf-8", newline="") as menu:
        db.execute("""
            CREATE TABLE IF NOT EXISTS menu_items (
                slug text PRIMARY KEY, name text NOT NULL, price integer NOT NULL CHECK (price > 0)
            )
            """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                item_slug text NOT NULL REFERENCES menu_items(slug),
                quantity integer NOT NULL CHECK (quantity BETWEEN 1 AND 10),
                unit_price integer NOT NULL CHECK (unit_price > 0)
            )
            """)
        with db.cursor() as cursor:
            cursor.executemany("""
                INSERT INTO menu_items (slug, name, price) VALUES (%s, %s, %s)
                ON CONFLICT (slug) DO UPDATE SET name = EXCLUDED.name, price = EXCLUDED.price
                """, [(row["slug"], row["name"], int(row["price"])) for row in csv.DictReader(menu)])


@app.get("/")
def home():
    with connect() as db:
        menu = db.execute("SELECT slug, name, price FROM menu_items ORDER BY name").fetchall()
        orders = db.execute("""
            SELECT o.id, m.name, o.quantity, o.unit_price * o.quantity AS total
            FROM orders o JOIN menu_items m ON m.slug = o.item_slug
            ORDER BY o.id DESC LIMIT 10
            """).fetchall()
    return render_template("index.html", menu=menu, orders=orders)


@app.post("/orders")
def order():
    quantity = request.form.get("quantity", type=int)
    if quantity is None or not 1 <= quantity <= 10:
        abort(400, "Choose a quantity between 1 and 10.")
    with connect() as db:
        result = db.execute("""
            INSERT INTO orders (item_slug, quantity, unit_price)
            SELECT slug, %s, price FROM menu_items WHERE slug = %s RETURNING id
            """, (quantity, request.form.get("item"))).fetchone()
        if result is None:
            abort(404, "Menu item not found.")
    return redirect(url_for("home"), code=303)


@app.get("/healthz")
def health():
    try:
        with connect() as db:
            db.execute("SELECT 1").fetchone()
    except (psycopg.Error, KeyError):
        return {"database": "unavailable"}, 503
    return {"database": "connected"}


if __name__ == "__main__":
    init_db()
    serve(app, host="0.0.0.0", port=8000)
