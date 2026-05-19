import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "pedi_deuna.db"

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript("""
    CREATE TABLE IF NOT EXISTS businesses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        slug TEXT NOT NULL UNIQUE,
        description TEXT,
        logo_url TEXT,
        business_type TEXT DEFAULT 'restaurant',
        primary_color TEXT DEFAULT '#EF4345',
        secondary_color TEXT DEFAULT '#6F3996',
        accent_color TEXT DEFAULT '#5CC6D0',
        background_color TEXT DEFAULT '#101020',
        text_color TEXT DEFAULT '#FFFFFF',
        status TEXT DEFAULT 'active',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        business_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        description TEXT,
        color TEXT DEFAULT '#5CC6D0',
        sort_order INTEGER DEFAULT 0,
        is_active INTEGER DEFAULT 1,
        FOREIGN KEY (business_id) REFERENCES businesses(id)
    );

    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        business_id INTEGER NOT NULL,
        category_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        short_description TEXT,
        full_description TEXT,
        price REAL DEFAULT 0,
        image_url TEXT,
        pictogram_url TEXT,
        is_available INTEGER DEFAULT 1,
        is_featured INTEGER DEFAULT 0,
        has_tacc INTEGER DEFAULT 0,
        is_vegan INTEGER DEFAULT 0,
        is_vegetarian INTEGER DEFAULT 0,
        allergens TEXT,
        sort_order INTEGER DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (business_id) REFERENCES businesses(id),
        FOREIGN KEY (category_id) REFERENCES categories(id)
    );

    CREATE TABLE IF NOT EXISTS quick_phrases (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        business_id INTEGER NOT NULL,
        category TEXT NOT NULL,
        phrase TEXT NOT NULL,
        spoken_text TEXT NOT NULL,
        color TEXT DEFAULT '#FCB643',
        sort_order INTEGER DEFAULT 0,
        is_active INTEGER DEFAULT 1,
        FOREIGN KEY (business_id) REFERENCES businesses(id)
    );

    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        business_id INTEGER NOT NULL,
        table_code TEXT,
        status TEXT DEFAULT 'new',
        total_amount REAL DEFAULT 0,
        spoken_message TEXT,
        notes TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (business_id) REFERENCES businesses(id)
    );

    CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_id INTEGER,
        product_name TEXT NOT NULL,
        quantity INTEGER DEFAULT 1,
        unit_price REAL DEFAULT 0,
        notes TEXT,
        FOREIGN KEY (order_id) REFERENCES orders(id)
    );

    CREATE TABLE IF NOT EXISTS assistance_requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        business_id INTEGER NOT NULL,
        table_code TEXT,
        request_type TEXT NOT NULL,
        message TEXT NOT NULL,
        status TEXT DEFAULT 'new',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (business_id) REFERENCES businesses(id)
    );
    """)

    conn.commit()
    seed_demo(conn)
    conn.close()

def create_business(conn, name, slug, description, business_type, categories, products, phrases):
    cur = conn.cursor()
    exists = cur.execute("SELECT id FROM businesses WHERE slug = ?", (slug,)).fetchone()
    if exists:
        return exists["id"]

    cur.execute("""
        INSERT INTO businesses 
        (name, slug, description, business_type)
        VALUES (?, ?, ?, ?)
    """, (name, slug, description, business_type))

    business_id = cur.lastrowid
    cat_ids = {}

    for index, cat in enumerate(categories):
        cur.execute("""
            INSERT INTO categories (business_id, name, description, color, sort_order)
            VALUES (?, ?, ?, ?, ?)
        """, (
            business_id,
            cat["name"],
            cat.get("description", ""),
            cat.get("color", "#5CC6D0"),
            index
        ))
        cat_ids[cat["name"]] = cur.lastrowid

    for index, p in enumerate(products):
        cur.execute("""
            INSERT INTO products 
            (business_id, category_id, name, short_description, full_description, price, image_url, sort_order)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            business_id,
            cat_ids[p["category"]],
            p["name"],
            p["description"],
            p["description"],
            p["price"],
            p["image"],
            index
        ))

    for index, phrase in enumerate(phrases):
        cur.execute("""
            INSERT INTO quick_phrases
            (business_id, category, phrase, spoken_text, color, sort_order)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            business_id,
            phrase.get("category", "custom"),
            phrase["phrase"],
            phrase["spoken_text"],
            phrase.get("color", "#FCB643"),
            index
        ))

    conn.commit()
    return business_id

def common_phrases():
    return [
        {"category": "pronouns", "phrase": "Yo", "spoken_text": "Yo", "color": "#FFF3A6"},
        {"category": "verbs", "phrase": "Quiero", "spoken_text": "Quiero", "color": "#C9F4C9"},
        {"category": "verbs", "phrase": "Necesito", "spoken_text": "Necesito", "color": "#C9F4C9"},
        {"category": "urgency", "phrase": "Ayuda", "spoken_text": "Necesito ayuda, por favor.", "color": "#FFC9C9"},
        {"category": "restaurant", "phrase": "Quiero pedir", "spoken_text": "Quiero pedir, por favor.", "color": "#EAF7FF"},
        {"category": "restaurant", "phrase": "Quiero pagar", "spoken_text": "Quiero pagar, por favor.", "color": "#EAF7FF"},
        {"category": "restaurant", "phrase": "No entiendo", "spoken_text": "No entiendo. ¿Podés repetir, por favor?", "color": "#FFC9C9"},
        {"category": "restaurant", "phrase": "Baño", "spoken_text": "Necesito ir al baño, por favor.", "color": "#E8D8FF"},
        {"category": "restaurant", "phrase": "Agua", "spoken_text": "Necesito agua, por favor.", "color": "#EAF7FF"},
        {"category": "restaurant", "phrase": "Sin TACC", "spoken_text": "Necesito una opción sin TACC, por favor.", "color": "#FFF3A6"},
    ]

def seed_demo(conn):
    create_business(
        conn,
        name="Café DeUna",
        slug="cafe-deuna",
        description="Carta accesible con apoyos de comunicación",
        business_type="restaurant",
        categories=[
            {"name": "Cafés", "color": "#EFE4D2"},
            {"name": "Bebidas", "color": "#5CC6D0"},
            {"name": "Dulces", "color": "#FCB643"},
            {"name": "Salados", "color": "#EF4345"},
        ],
        products=[
            {"category": "Cafés", "name": "Espresso", "description": "Espresso corto o jarrito.", "price": 13000, "image": "https://images.unsplash.com/photo-1514432324607-a09d9b4aefdd?q=80&w=600&auto=format&fit=crop"},
            {"category": "Cafés", "name": "Café con leche", "description": "Café con leche.", "price": 20000, "image": "https://images.unsplash.com/photo-1509042239860-f550ce710b93?q=80&w=600&auto=format&fit=crop"},
            {"category": "Bebidas", "name": "Agua con y sin gas", "description": "Agua mineral con o sin gas.", "price": 7000, "image": "https://images.unsplash.com/photo-1523362628745-0c100150b504?q=80&w=600&auto=format&fit=crop"},
            {"category": "Bebidas", "name": "Jugo de naranja", "description": "Jugo de naranja.", "price": 10000, "image": "https://images.unsplash.com/photo-1600271886742-f049cd451bba?q=80&w=600&auto=format&fit=crop"},
            {"category": "Dulces", "name": "Medialunas", "description": "Medialunas.", "price": 7000, "image": "https://images.unsplash.com/photo-1620146344904-097a0002d797?q=80&w=600&auto=format&fit=crop"},
            {"category": "Salados", "name": "Sándwich de jamón y queso", "description": "Pan árabe o pan de miga.", "price": 22000, "image": "https://images.unsplash.com/photo-1528736235302-52922df5c122?q=80&w=600&auto=format&fit=crop"},
        ],
        phrases=common_phrases()
    )

    create_business(
        conn,
        name="Pizzería Luna",
        slug="pizzeria-luna",
        description="Menú accesible de pizzas, empanadas y bebidas",
        business_type="restaurant",
        categories=[
            {"name": "Pizzas", "color": "#EF4345"},
            {"name": "Empanadas", "color": "#FCB643"},
            {"name": "Bebidas", "color": "#5CC6D0"},
            {"name": "Postres", "color": "#6F3996"},
        ],
        products=[
            {"category": "Pizzas", "name": "Pizza muzzarella", "description": "Pizza con salsa de tomate, muzzarella y orégano.", "price": 9500, "image": "https://images.unsplash.com/photo-1513104890138-7c749659a591?q=80&w=600&auto=format&fit=crop"},
            {"category": "Pizzas", "name": "Pizza napolitana", "description": "Pizza con muzzarella, tomate y ajo.", "price": 10500, "image": "https://images.unsplash.com/photo-1604382355076-af4b0eb60143?q=80&w=600&auto=format&fit=crop"},
            {"category": "Empanadas", "name": "Empanada de carne", "description": "Empanada al horno de carne suave.", "price": 1500, "image": "https://images.unsplash.com/photo-1601050690597-df0568f70950?q=80&w=600&auto=format&fit=crop"},
            {"category": "Empanadas", "name": "Empanada de jamón y queso", "description": "Empanada al horno de jamón y queso.", "price": 1500, "image": "https://images.unsplash.com/photo-1601050690597-df0568f70950?q=80&w=600&auto=format&fit=crop"},
            {"category": "Bebidas", "name": "Gaseosa", "description": "Gaseosa de 500 ml.", "price": 2500, "image": "https://images.unsplash.com/photo-1581006852262-e4307cf6283a?q=80&w=600&auto=format&fit=crop"},
            {"category": "Postres", "name": "Flan", "description": "Flan con dulce de leche.", "price": 3200, "image": "https://images.unsplash.com/photo-1551024506-0bccd828d307?w=900"},
        ],
        phrases=common_phrases()
    )

    create_business(
        conn,
        name="Restaurante Norte",
        slug="restaurante-norte",
        description="Carta accesible para almuerzos y cenas",
        business_type="restaurant",
        categories=[
            {"name": "Entradas", "color": "#FCB643"},
            {"name": "Platos", "color": "#EF4345"},
            {"name": "Bebidas", "color": "#5CC6D0"},
            {"name": "Postres", "color": "#6F3996"},
        ],
        products=[
            {"category": "Entradas", "name": "Papas fritas", "description": "Porción de papas fritas.", "price": 4800, "image": "https://images.unsplash.com/photo-1573080496219-bb080dd4f877?q=80&w=600&auto=format&fit=crop"},
            {"category": "Platos", "name": "Milanesa con papas", "description": "Milanesa de carne con papas fritas.", "price": 8500, "image": "https://images.unsplash.com/photo-1633436374961-09b92742047b?w=900"},
            {"category": "Platos", "name": "Hamburguesa completa", "description": "Hamburguesa con queso, lechuga, tomate y papas.", "price": 9200, "image": "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=900"},
            {"category": "Bebidas", "name": "Limonada", "description": "Limonada fresca con menta.", "price": 2600, "image": "https://images.unsplash.com/photo-1621263764928-df1444c5e859?w=900"},
            {"category": "Postres", "name": "Brownie", "description": "Brownie de chocolate.", "price": 3900, "image": "https://images.unsplash.com/photo-1606313564200-e75d5e30476c?q=80&w=600&auto=format&fit=crop"},
        ],
        phrases=common_phrases()
    )

    # Mantengo el slug demo para compatibilidad
    create_business(
        conn,
        name="Demo Pedí DeUna",
        slug="demo",
        description="Local demo de prueba",
        business_type="restaurant",
        categories=[
            {"name": "Platos", "color": "#FCB643"},
            {"name": "Bebidas", "color": "#5CC6D0"},
            {"name": "Postres", "color": "#EF4345"},
        ],
        products=[
            {"category": "Platos", "name": "Milanesa con papas", "description": "Milanesa de carne con papas fritas.", "price": 8500, "image": "https://images.unsplash.com/photo-1633436374961-09b92742047b?w=900"},
            {"category": "Platos", "name": "Hamburguesa completa", "description": "Hamburguesa con queso, lechuga, tomate y papas.", "price": 9200, "image": "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=900"},
            {"category": "Bebidas", "name": "Agua", "description": "Botella de agua sin gas.", "price": 1800, "image": "https://images.unsplash.com/photo-1523362628745-0c100150b504?w=900"},
            {"category": "Postres", "name": "Flan con dulce de leche", "description": "Flan casero con dulce de leche.", "price": 3200, "image": "https://images.unsplash.com/photo-1551024506-0bccd828d307?w=900"},
        ],
        phrases=common_phrases()
    )
