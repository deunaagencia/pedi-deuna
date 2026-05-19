from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List
from pathlib import Path
import re

from .db import get_connection, init_db

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(
    title="Pedí DeUna API",
    description="Sistema multi-local para cartas accesibles, pedidos y comunicación",
    version="0.3.0"
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.on_event("startup")
def startup_event():
    init_db()

def row_to_dict(row):
    return dict(row) if row else None

def make_slug(text: str):
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9áéíóúñü\s-]", "", text)
    repl = {
        "á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u",
        "ñ": "n", "ü": "u"
    }
    for k, v in repl.items():
        text = text.replace(k, v)
    text = re.sub(r"[\s_]+", "-", text)
    text = re.sub(r"-+", "-", text)
    return text.strip("-") or "local"

@app.get("/")
def home():
    return RedirectResponse("/admin")

@app.get("/admin")
def admin_page():
    return FileResponse(STATIC_DIR / "admin.html")

@app.get("/dashboard")
def dashboard_page():
    return FileResponse(STATIC_DIR / "admin.html")

@app.get("/dashboard/{slug}")
def dashboard_business_page(slug: str):
    return FileResponse(STATIC_DIR / "admin.html")

@app.get("/restaurantes")
def restaurants_page():
    return FileResponse(STATIC_DIR / "restaurants.html")

@app.get("/l/{slug}")
def public_app(slug: str):
    return FileResponse(STATIC_DIR / "public.html")

# -------------------------
# PUBLIC
# -------------------------

@app.get("/api/public/businesses/{slug}")
def get_public_business(slug: str):
    conn = get_connection()
    cur = conn.cursor()

    business = cur.execute(
        "SELECT * FROM businesses WHERE slug = ? AND status = 'active'",
        (slug,)
    ).fetchone()

    if not business:
        conn.close()
        raise HTTPException(status_code=404, detail="Local no encontrado")

    business_id = business["id"]

    categories = cur.execute("""
        SELECT * FROM categories
        WHERE business_id = ? AND is_active = 1
        ORDER BY sort_order ASC, id ASC
    """, (business_id,)).fetchall()

    products = cur.execute("""
        SELECT * FROM products
        WHERE business_id = ? AND is_available = 1
        ORDER BY sort_order ASC, id ASC
    """, (business_id,)).fetchall()

    quick_phrases = cur.execute("""
        SELECT * FROM quick_phrases
        WHERE business_id = ? AND is_active = 1
        ORDER BY sort_order ASC, id ASC
    """, (business_id,)).fetchall()

    conn.close()

    return {
        "business": row_to_dict(business),
        "categories": [row_to_dict(r) for r in categories],
        "products": [row_to_dict(r) for r in products],
        "quick_phrases": [row_to_dict(r) for r in quick_phrases],
    }

# -------------------------
# BUSINESSES
# -------------------------

class BusinessCreate(BaseModel):
    name: str
    slug: str = ""
    description: str = ""
    business_type: str = "restaurant"
    phone: str = ""
    email: str = ""
    address: str = ""

class BusinessUpdate(BaseModel):
    name: str
    slug: str
    description: str = ""
    business_type: str = "restaurant"
    status: str = "active"

@app.get("/api/businesses")
def list_businesses():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM businesses ORDER BY id DESC").fetchall()
    conn.close()
    return [row_to_dict(r) for r in rows]

@app.get("/api/businesses/{business_id}")
def get_business(business_id: int):
    conn = get_connection()
    business = conn.execute("SELECT * FROM businesses WHERE id = ?", (business_id,)).fetchone()
    conn.close()
    if not business:
        raise HTTPException(status_code=404, detail="Local no encontrado")
    return row_to_dict(business)

@app.get("/api/businesses/slug/{slug}")
def get_business_by_slug(slug: str):
    conn = get_connection()
    business = conn.execute("SELECT * FROM businesses WHERE slug = ?", (slug,)).fetchone()
    conn.close()
    if not business:
        raise HTTPException(status_code=404, detail="Local no encontrado")
    return row_to_dict(business)

@app.post("/api/businesses")
def create_business(payload: BusinessCreate):
    conn = get_connection()
    cur = conn.cursor()
    slug = make_slug(payload.slug or payload.name)

    exists = cur.execute("SELECT id FROM businesses WHERE slug = ?", (slug,)).fetchone()
    if exists:
        conn.close()
        raise HTTPException(status_code=400, detail="Ya existe un local con esa URL")

    cur.execute("""
        INSERT INTO businesses (name, slug, description, business_type, status)
        VALUES (?, ?, ?, ?, 'active')
    """, (payload.name, slug, payload.description, payload.business_type))
    conn.commit()
    business_id = cur.lastrowid

    # Categorías y frases base para que el local ya funcione
    default_categories = [
        ("Cafés", "Bebidas calientes", "#EFE4D2"),
        ("Bebidas", "Bebidas frías", "#5CC6D0"),
        ("Dulces", "Opciones dulces", "#FCB643"),
        ("Salados", "Opciones saladas", "#EF4345"),
    ]
    for i, (name, desc, color) in enumerate(default_categories):
        cur.execute("""
            INSERT INTO categories (business_id, name, description, color, sort_order)
            VALUES (?, ?, ?, ?, ?)
        """, (business_id, name, desc, color, i))

    default_phrases = [
        ("pronouns", "Yo", "Yo", "#FFF3A6"),
        ("verbs", "Quiero", "Quiero", "#C9F4C9"),
        ("verbs", "Necesito", "Necesito", "#C9F4C9"),
        ("urgency", "Ayuda", "Necesito ayuda, por favor.", "#FFC9C9"),
        ("restaurant", "Quiero pedir", "Quiero pedir, por favor.", "#EAF7FF"),
        ("restaurant", "Quiero pagar", "Quiero pagar, por favor.", "#EAF7FF"),
        ("restaurant", "No entiendo", "No entiendo. ¿Podés repetir, por favor?", "#FFC9C9"),
        ("restaurant", "Baño", "Necesito ir al baño, por favor.", "#E8D8FF"),
    ]
    for i, (cat, phrase, spoken, color) in enumerate(default_phrases):
        cur.execute("""
            INSERT INTO quick_phrases (business_id, category, phrase, spoken_text, color, sort_order)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (business_id, cat, phrase, spoken, color, i))

    conn.commit()
    business = cur.execute("SELECT * FROM businesses WHERE id = ?", (business_id,)).fetchone()
    conn.close()
    return row_to_dict(business)

@app.put("/api/businesses/{business_id}")
def update_business(business_id: int, payload: BusinessUpdate):
    conn = get_connection()
    cur = conn.cursor()
    slug = make_slug(payload.slug)

    exists = cur.execute(
        "SELECT id FROM businesses WHERE slug = ? AND id != ?",
        (slug, business_id)
    ).fetchone()
    if exists:
        conn.close()
        raise HTTPException(status_code=400, detail="Ya existe otro local con esa URL")

    cur.execute("""
        UPDATE businesses
        SET name = ?, slug = ?, description = ?, business_type = ?, status = ?
        WHERE id = ?
    """, (payload.name, slug, payload.description, payload.business_type, payload.status, business_id))
    conn.commit()
    business = cur.execute("SELECT * FROM businesses WHERE id = ?", (business_id,)).fetchone()
    conn.close()
    if not business:
        raise HTTPException(status_code=404, detail="Local no encontrado")
    return row_to_dict(business)

@app.delete("/api/businesses/{business_id}")
def delete_business(business_id: int):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM order_items WHERE order_id IN (SELECT id FROM orders WHERE business_id = ?)", (business_id,))
    cur.execute("DELETE FROM orders WHERE business_id = ?", (business_id,))
    cur.execute("DELETE FROM assistance_requests WHERE business_id = ?", (business_id,))
    cur.execute("DELETE FROM products WHERE business_id = ?", (business_id,))
    cur.execute("DELETE FROM categories WHERE business_id = ?", (business_id,))
    cur.execute("DELETE FROM quick_phrases WHERE business_id = ?", (business_id,))
    cur.execute("DELETE FROM businesses WHERE id = ?", (business_id,))
    conn.commit()
    conn.close()
    return {"message": "Local eliminado"}

# -------------------------
# CATEGORIES
# -------------------------

class CategoryCreate(BaseModel):
    business_id: int
    name: str
    description: str = ""
    color: str = "#5CC6D0"

class CategoryUpdate(BaseModel):
    name: str
    description: str = ""
    color: str = "#5CC6D0"
    is_active: bool = True

@app.get("/api/businesses/{business_id}/categories")
def list_categories(business_id: int):
    conn = get_connection()
    rows = conn.execute("""
        SELECT * FROM categories WHERE business_id = ?
        ORDER BY sort_order ASC, id ASC
    """, (business_id,)).fetchall()
    conn.close()
    return [row_to_dict(r) for r in rows]

@app.post("/api/categories")
def create_category(payload: CategoryCreate):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO categories (business_id, name, description, color)
        VALUES (?, ?, ?, ?)
    """, (payload.business_id, payload.name, payload.description, payload.color))
    conn.commit()
    category_id = cur.lastrowid
    category = cur.execute("SELECT * FROM categories WHERE id = ?", (category_id,)).fetchone()
    conn.close()
    return row_to_dict(category)

@app.put("/api/categories/{category_id}")
def update_category(category_id: int, payload: CategoryUpdate):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        UPDATE categories
        SET name = ?, description = ?, color = ?, is_active = ?
        WHERE id = ?
    """, (payload.name, payload.description, payload.color, 1 if payload.is_active else 0, category_id))
    conn.commit()
    row = cur.execute("SELECT * FROM categories WHERE id = ?", (category_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Categoría no encontrada")
    return row_to_dict(row)

@app.delete("/api/categories/{category_id}")
def delete_category(category_id: int):
    conn = get_connection()
    cur = conn.cursor()
    products = cur.execute("SELECT COUNT(*) AS count FROM products WHERE category_id = ?", (category_id,)).fetchone()
    if products["count"] > 0:
        conn.close()
        raise HTTPException(status_code=400, detail="No se puede eliminar una categoría con productos")
    cur.execute("DELETE FROM categories WHERE id = ?", (category_id,))
    conn.commit()
    conn.close()
    return {"message": "Categoría eliminada"}

# -------------------------
# PRODUCTS
# -------------------------

class ProductCreate(BaseModel):
    business_id: int
    category_id: int
    name: str
    short_description: str = ""
    full_description: str = ""
    price: float = 0
    image_url: str = ""
    is_available: bool = True

class ProductUpdate(BaseModel):
    category_id: int
    name: str
    short_description: str = ""
    full_description: str = ""
    price: float = 0
    image_url: str = ""
    is_available: bool = True

@app.get("/api/businesses/{business_id}/products")
def list_products(business_id: int):
    conn = get_connection()
    rows = conn.execute("""
        SELECT p.*, c.name AS category_name
        FROM products p
        LEFT JOIN categories c ON c.id = p.category_id
        WHERE p.business_id = ?
        ORDER BY p.sort_order ASC, p.id DESC
    """, (business_id,)).fetchall()
    conn.close()
    return [row_to_dict(r) for r in rows]

@app.post("/api/products")
def create_product(payload: ProductCreate):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO products
        (business_id, category_id, name, short_description, full_description, price, image_url, is_available)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        payload.business_id,
        payload.category_id,
        payload.name,
        payload.short_description,
        payload.full_description or payload.short_description,
        payload.price,
        payload.image_url,
        1 if payload.is_available else 0
    ))
    conn.commit()
    product_id = cur.lastrowid
    product = cur.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    conn.close()
    return row_to_dict(product)

@app.put("/api/products/{product_id}")
def update_product(product_id: int, payload: ProductUpdate):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        UPDATE products
        SET category_id = ?, name = ?, short_description = ?, full_description = ?,
            price = ?, image_url = ?, is_available = ?
        WHERE id = ?
    """, (
        payload.category_id,
        payload.name,
        payload.short_description,
        payload.full_description or payload.short_description,
        payload.price,
        payload.image_url,
        1 if payload.is_available else 0,
        product_id
    ))
    conn.commit()
    product = cur.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    conn.close()
    if not product:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return row_to_dict(product)

@app.delete("/api/products/{product_id}")
def delete_product(product_id: int):
    conn = get_connection()
    conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
    conn.commit()
    conn.close()
    return {"message": "Producto eliminado"}

# -------------------------
# QUICK PHRASES
# -------------------------

class PhraseCreate(BaseModel):
    business_id: int
    category: str = "custom"
    phrase: str
    spoken_text: str
    color: str = "#FCB643"

class PhraseUpdate(BaseModel):
    category: str = "custom"
    phrase: str
    spoken_text: str
    color: str = "#FCB643"
    is_active: bool = True

@app.get("/api/businesses/{business_id}/quick-phrases")
def list_quick_phrases(business_id: int):
    conn = get_connection()
    rows = conn.execute("""
        SELECT * FROM quick_phrases WHERE business_id = ?
        ORDER BY sort_order ASC, id ASC
    """, (business_id,)).fetchall()
    conn.close()
    return [row_to_dict(r) for r in rows]

@app.post("/api/quick-phrases")
def create_quick_phrase(payload: PhraseCreate):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO quick_phrases (business_id, category, phrase, spoken_text, color)
        VALUES (?, ?, ?, ?, ?)
    """, (
        payload.business_id,
        payload.category,
        payload.phrase,
        payload.spoken_text,
        payload.color
    ))
    conn.commit()
    phrase_id = cur.lastrowid
    phrase = cur.execute("SELECT * FROM quick_phrases WHERE id = ?", (phrase_id,)).fetchone()
    conn.close()
    return row_to_dict(phrase)

@app.put("/api/quick-phrases/{phrase_id}")
def update_quick_phrase(phrase_id: int, payload: PhraseUpdate):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        UPDATE quick_phrases
        SET category = ?, phrase = ?, spoken_text = ?, color = ?, is_active = ?
        WHERE id = ?
    """, (
        payload.category,
        payload.phrase,
        payload.spoken_text,
        payload.color,
        1 if payload.is_active else 0,
        phrase_id
    ))
    conn.commit()
    phrase = cur.execute("SELECT * FROM quick_phrases WHERE id = ?", (phrase_id,)).fetchone()
    conn.close()
    if not phrase:
        raise HTTPException(status_code=404, detail="Frase no encontrada")
    return row_to_dict(phrase)

@app.delete("/api/quick-phrases/{phrase_id}")
def delete_quick_phrase(phrase_id: int):
    conn = get_connection()
    conn.execute("DELETE FROM quick_phrases WHERE id = ?", (phrase_id,))
    conn.commit()
    conn.close()
    return {"message": "Frase eliminada"}

# -------------------------
# ORDERS AND REQUESTS
# -------------------------

class OrderItemIn(BaseModel):
    product_id: int
    product_name: str
    quantity: int = 1
    unit_price: float = 0
    notes: str = ""

class OrderCreate(BaseModel):
    business_id: int
    table_code: str = ""
    total_amount: float = 0
    spoken_message: str = ""
    notes: str = ""
    items: List[OrderItemIn]

@app.post("/api/orders")
def create_order(payload: OrderCreate):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO orders (business_id, table_code, total_amount, spoken_message, notes)
        VALUES (?, ?, ?, ?, ?)
    """, (
        payload.business_id,
        payload.table_code,
        payload.total_amount,
        payload.spoken_message,
        payload.notes
    ))

    order_id = cur.lastrowid

    for item in payload.items:
        cur.execute("""
            INSERT INTO order_items
            (order_id, product_id, product_name, quantity, unit_price, notes)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            order_id,
            item.product_id,
            item.product_name,
            item.quantity,
            item.unit_price,
            item.notes
        ))

    conn.commit()
    order = cur.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    conn.close()

    return {"message": "Pedido creado", "order": row_to_dict(order)}

@app.get("/api/businesses/{business_id}/orders")
def list_orders(business_id: int):
    conn = get_connection()
    orders = conn.execute("""
        SELECT * FROM orders
        WHERE business_id = ?
        ORDER BY id DESC
    """, (business_id,)).fetchall()

    result = []
    for order in orders:
        items = conn.execute("""
            SELECT * FROM order_items WHERE order_id = ?
        """, (order["id"],)).fetchall()
        result.append({
            **row_to_dict(order),
            "items": [row_to_dict(i) for i in items]
        })

    conn.close()
    return result

@app.put("/api/orders/{order_id}/status")
def update_order_status(order_id: int, status: str):
    conn = get_connection()
    conn.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
    conn.commit()
    conn.close()
    return {"message": "Estado actualizado"}

class AssistanceCreate(BaseModel):
    business_id: int
    table_code: str = ""
    request_type: str
    message: str

@app.post("/api/assistance-requests")
def create_assistance_request(payload: AssistanceCreate):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO assistance_requests
        (business_id, table_code, request_type, message)
        VALUES (?, ?, ?, ?)
    """, (
        payload.business_id,
        payload.table_code,
        payload.request_type,
        payload.message
    ))
    conn.commit()
    request_id = cur.lastrowid
    req = cur.execute("SELECT * FROM assistance_requests WHERE id = ?", (request_id,)).fetchone()
    conn.close()
    return {"message": "Solicitud creada", "request": row_to_dict(req)}

@app.get("/api/businesses/{business_id}/assistance-requests")
def list_assistance_requests(business_id: int):
    conn = get_connection()
    rows = conn.execute("""
        SELECT * FROM assistance_requests
        WHERE business_id = ?
        ORDER BY id DESC
    """, (business_id,)).fetchall()
    conn.close()
    return [row_to_dict(r) for r in rows]
