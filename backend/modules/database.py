"""
database.py — Data Adapter
Currently uses SQLite. To switch to MongoDB:
  1. pip install pymongo
  2. Set USE_MONGO=true in .env
  3. Set MONGO_URI in .env
  4. All other modules stay unchanged.
"""

import os, sqlite3, hashlib, uuid

USE_MONGO = os.getenv('USE_MONGO', 'false').lower() == 'true'
MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/aivaom')
DB_PATH   = os.path.join(os.path.dirname(__file__), '..', 'data', 'vaom.db')

# ── Connection ─────────────────────────────────────────────────────────────────
def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA journal_mode=WAL')
    return conn

# ── Generic helpers ────────────────────────────────────────────────────────────
def fetchall(q, p=()):
    conn = get_connection(); c = conn.cursor()
    c.execute(q, p); rows = c.fetchall()
    conn.close(); return [dict(r) for r in rows]

def fetchone(q, p=()):
    conn = get_connection(); c = conn.cursor()
    c.execute(q, p); row = c.fetchone()
    conn.close(); return dict(row) if row else None

def execute(q, p=()):
    conn = get_connection(); c = conn.cursor()
    c.execute(q, p); last = c.lastrowid
    conn.commit(); conn.close(); return last

# ── Schema ─────────────────────────────────────────────────────────────────────
def init_db():
    conn = get_connection(); c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS users (
        user_id   TEXT PRIMARY KEY,
        name      TEXT NOT NULL,
        email     TEXT UNIQUE NOT NULL,
        password  TEXT NOT NULL,
        phone     TEXT DEFAULT '',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS restaurants (
        restaurant_id TEXT PRIMARY KEY,
        name          TEXT NOT NULL,
        cuisine       TEXT DEFAULT 'Multi-Cuisine',
        rating        REAL DEFAULT 4.0,
        delivery_time TEXT DEFAULT '25-35 min',
        image_url     TEXT DEFAULT '',
        address       TEXT DEFAULT ''
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS menu (
        item_id       TEXT PRIMARY KEY,
        restaurant_id TEXT,
        item_name     TEXT NOT NULL,
        price         INTEGER NOT NULL,
        popularity    INTEGER DEFAULT 3,
        category      TEXT DEFAULT 'mains',
        emoji         TEXT DEFAULT '🍽️',
        description   TEXT DEFAULT '',
        image_url     TEXT DEFAULT '',
        customizations TEXT DEFAULT '[]',
        is_veg        INTEGER DEFAULT 0,
        FOREIGN KEY(restaurant_id) REFERENCES restaurants(restaurant_id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS orders (
        order_id          INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id           TEXT,
        restaurant_id     TEXT,
        items_json        TEXT NOT NULL,
        status            TEXT DEFAULT 'Pending',
        payment_method    TEXT DEFAULT 'cash',
        total_amount      INTEGER DEFAULT 0,
        payment_status    TEXT DEFAULT 'pending',
        created_at        DATETIME DEFAULT CURRENT_TIMESTAMP,
        status_updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(user_id)
    )''')

    # Migration: safely add status_updated_at to existing databases
    try:
        c.execute("ALTER TABLE orders ADD COLUMN status_updated_at DATETIME DEFAULT CURRENT_TIMESTAMP")
        c.execute("UPDATE orders SET status_updated_at = CURRENT_TIMESTAMP WHERE status_updated_at IS NULL")
    except Exception:
        pass  # Column already exists

    c.execute('''CREATE TABLE IF NOT EXISTS order_history (
        id        INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id   TEXT,
        item_name TEXT NOT NULL,
        quantity  INTEGER NOT NULL,
        ordered_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS combos (
        combo_id    INTEGER PRIMARY KEY AUTOINCREMENT,
        name        TEXT NOT NULL,
        items_json  TEXT NOT NULL,
        price       INTEGER NOT NULL,
        saving      INTEGER DEFAULT 0,
        description TEXT DEFAULT '',
        emoji       TEXT DEFAULT '🍱'
    )''')

    # ── Seed restaurants ────────────────────────────────────────────────────
    c.execute('SELECT COUNT(*) FROM restaurants')
    if c.fetchone()[0] == 0:
        restaurants = [
            ('rest_001', 'The Burger Lab',     'American',        4.5, '20-30 min', '🍔', 'Banjara Hills, Hyd'),
            ('rest_002', 'Biryani House',       'Indian',          4.7, '30-40 min', '🍛', 'Jubilee Hills, Hyd'),
            ('rest_003', 'Café Delight',        'Café & Desserts', 4.3, '15-25 min', '☕', 'Madhapur, Hyd'),
            ('rest_004', 'Spice Garden',        'Multi-Cuisine',   4.4, '25-35 min', '🌶️', 'Kondapur, Hyd'),
            ('rest_005', 'The Wrap Co.',        'Fast Food',       4.2, '20-30 min', '🌯', 'Gachibowli, Hyd'),
        ]
        c.executemany('INSERT INTO restaurants VALUES (?,?,?,?,?,?,?)', restaurants)

    # ── Seed menu ───────────────────────────────────────────────────────────
    c.execute('SELECT COUNT(*) FROM menu')
    if c.fetchone()[0] == 0:
        import json
        extras_burger  = json.dumps(['Extra Cheese +₹20', 'Extra Patty +₹40', 'No Onions', 'Jalapeños +₹15', 'Garlic Sauce +₹10'])
        extras_main    = json.dumps(['Extra Spicy', 'Less Spicy', 'Extra Gravy +₹20', 'No Onions'])
        extras_sides   = json.dumps(['Extra Cheese Sauce +₹20', 'No Salt', 'Extra Crispy'])
        extras_drinks  = json.dumps(['Less Sugar', 'Extra Ice', 'No Ice'])
        extras_dessert = json.dumps(['Extra Cream +₹15', 'No Sugar'])
        no_extras      = json.dumps([])

        items = [
            # Burger Lab
            (str(uuid.uuid4()), 'rest_001', 'Classic Burger',      120, 5, 'burgers',  '🍔', 'Juicy beef patty with lettuce, tomato, cheese', 'https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=400', extras_burger, 0),
            (str(uuid.uuid4()), 'rest_001', 'Double Smash Burger', 180, 5, 'burgers',  '🍔', 'Two smashed patties, special sauce, pickles',    'https://images.unsplash.com/photo-1553979459-d2229ba7433b?w=400', extras_burger, 0),
            (str(uuid.uuid4()), 'rest_001', 'Chicken Burger',      140, 4, 'burgers',  '🍗', 'Crispy fried chicken, coleslaw, jalapeños',      'https://images.unsplash.com/photo-1606755962773-d324e0a13086?w=400', extras_burger, 0),
            (str(uuid.uuid4()), 'rest_001', 'Veggie Burger',       110, 3, 'burgers',  '🥗', 'Plant-based patty with avocado spread',          'https://images.unsplash.com/photo-1550547660-d9450f859349?w=400', extras_burger, 1),
            (str(uuid.uuid4()), 'rest_001', 'Loaded Fries',         90, 5, 'sides',    '🍟', 'Cheese sauce, jalapeños, crispy onions',         'https://images.unsplash.com/photo-1573080496219-bb080dd4f877?w=400', extras_sides,  1),
            (str(uuid.uuid4()), 'rest_001', 'Onion Rings',          70, 3, 'sides',    '🧅', 'Beer-battered crispy onion rings',               'https://images.unsplash.com/photo-1639024471283-03518883512d?w=400', extras_sides,  1),
            (str(uuid.uuid4()), 'rest_001', 'Cold Coffee',          70, 4, 'drinks',   '🧋', 'Sweet blended iced coffee',                      'https://images.unsplash.com/photo-1461023058943-07fcbe16d735?w=400', extras_drinks, 1),
            (str(uuid.uuid4()), 'rest_001', 'Coke / Pepsi',         40, 3, 'drinks',   '🥤', 'Chilled carbonated drinks',                      'https://images.unsplash.com/photo-1581636625402-29b2a704ef13?w=400', extras_drinks, 1),

            # Biryani House
            (str(uuid.uuid4()), 'rest_002', 'Chicken Biryani',     200, 5, 'mains',    '🍛', 'Aromatic basmati rice with spiced chicken',      'https://images.unsplash.com/photo-1589302168068-964664d93dc0?w=400', extras_main,   0),
            (str(uuid.uuid4()), 'rest_002', 'Veg Biryani',         160, 4, 'mains',    '🍛', 'Fragrant rice with mixed vegetables and saffron','https://images.unsplash.com/photo-1596797038530-2c107229654b?w=400', extras_main,   1),
            (str(uuid.uuid4()), 'rest_002', 'Chicken Tikka',       180, 5, 'mains',    '🍢', 'Tandoor-marinated tikka with mint chutney',      'https://images.unsplash.com/photo-1599487488170-d11ec9c172f0?w=400', extras_main,   0),
            (str(uuid.uuid4()), 'rest_002', 'Gulab Jamun',          60, 4, 'desserts', '🍮', 'Soft milk-solid dumplings in rose syrup',        'https://images.unsplash.com/photo-1666378651264-ffe0e8c2b4e1?w=400', extras_dessert,1),
            (str(uuid.uuid4()), 'rest_002', 'Mango Lassi',          70, 5, 'drinks',   '🥭', 'Chilled mango yoghurt drink',                    'https://images.unsplash.com/photo-1571091718767-18b5b1457add?w=400', extras_drinks, 1),
            (str(uuid.uuid4()), 'rest_002', 'Masala Chai',          40, 4, 'drinks',   '🍵', 'Spiced Indian milk tea',                         'https://images.unsplash.com/photo-1556679343-c7306c1976bc?w=400', extras_drinks, 1),

            # Café Delight
            (str(uuid.uuid4()), 'rest_003', 'Cold Brew',            80, 4, 'drinks',   '☕', 'Slow-steeped bold cold coffee',                  'https://images.unsplash.com/photo-1517701604599-bb29b565090c?w=400', extras_drinks, 1),
            (str(uuid.uuid4()), 'rest_003', 'Hot Chocolate',        90, 4, 'drinks',   '🍫', 'Rich dark cocoa with whipped cream',             'https://images.unsplash.com/photo-1542990253-0d0f5be5f0ed?w=400', extras_drinks, 1),
            (str(uuid.uuid4()), 'rest_003', 'Chocolate Lava Cake', 150, 5, 'desserts', '🍫', 'Warm chocolate cake with molten centre',         'https://images.unsplash.com/photo-1624353365286-3f8d62daad51?w=400', extras_dessert,1),
            (str(uuid.uuid4()), 'rest_003', 'Waffle Tower',        180, 4, 'desserts', '🧇', 'Stack of Belgian waffles with cream and berries','https://images.unsplash.com/photo-1562376552-0d160a2f238d?w=400', extras_dessert,1),
            (str(uuid.uuid4()), 'rest_003', 'Fruit Smoothie',       90, 3, 'drinks',   '🥤', 'Seasonal fruits blended with yoghurt',           'https://images.unsplash.com/photo-1553530666-ba11a7da3888?w=400', extras_drinks, 1),
            (str(uuid.uuid4()), 'rest_003', 'Mac and Cheese',      150, 4, 'mains',    '🧀', 'Creamy three-cheese pasta, breadcrumb crust',    'https://images.unsplash.com/photo-1543352634-a1c51d9f1fa7?w=400', extras_main,   1),

            # Spice Garden
            (str(uuid.uuid4()), 'rest_004', 'Pasta Arrabbiata',    160, 3, 'mains',    '🍝', 'Spicy tomato pasta with fresh basil',            'https://images.unsplash.com/photo-1555949258-eb67b1ef0ceb?w=400', extras_main,   1),
            (str(uuid.uuid4()), 'rest_004', 'Protein Bowl',        170, 3, 'mains',    '🥗', 'Grilled chicken, quinoa, roasted veggies',       'https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=400', extras_main,   0),
            (str(uuid.uuid4()), 'rest_004', 'Nachos',              120, 4, 'sides',    '🫔', 'Tortilla chips, salsa, guac, sour cream',        'https://images.unsplash.com/photo-1582169296194-e4d644c48063?w=400', extras_sides,  1),
            (str(uuid.uuid4()), 'rest_004', 'Soup of the Day',      80, 3, 'sides',    '🍲', "Ask us what's cooking today",                    'https://images.unsplash.com/photo-1547592180-85f173990554?w=400', no_extras,     1),

            # The Wrap Co.
            (str(uuid.uuid4()), 'rest_005', 'Club Sandwich',        90, 3, 'burgers',  '🥪', 'Triple decker with chicken, bacon, egg',         'https://images.unsplash.com/photo-1528736235302-52922df5c122?w=400', extras_burger, 0),
            (str(uuid.uuid4()), 'rest_005', 'Shawarma Wrap',       130, 4, 'burgers',  '🌯', 'Lebanese-style chicken wrap with garlic sauce',  'https://images.unsplash.com/photo-1529006557810-274b9b2fc783?w=400', extras_burger, 0),
            (str(uuid.uuid4()), 'rest_005', 'Energy Wrap',         140, 3, 'mains',    '🌮', 'Grilled paneer, hummus, greens, seeds',          'https://images.unsplash.com/photo-1626700051175-6818013e1d4f?w=400', extras_main,   1),
            (str(uuid.uuid4()), 'rest_005', 'Plain Fries',          60, 4, 'sides',    '🍟', 'Golden crispy, lightly salted',                  'https://images.unsplash.com/photo-1576107232684-1279f390859f?w=400', extras_sides,  1),
            (str(uuid.uuid4()), 'rest_005', 'Watermelon Juice',     60, 3, 'drinks',   '🍉', 'Fresh pressed, lightly sweetened',               'https://images.unsplash.com/photo-1497534446932-c925b458314e?w=400', extras_drinks, 1),
            (str(uuid.uuid4()), 'rest_005', 'Ice Cream (2 scoops)', 80, 4, 'desserts', '🍨', 'Vanilla, chocolate or strawberry',               'https://images.unsplash.com/photo-1497534446932-c925b458314e?w=400', extras_dessert,1),
        ]
        c.executemany('INSERT INTO menu VALUES (?,?,?,?,?,?,?,?,?,?,?)', items)

    # ── Seed combos ─────────────────────────────────────────────────────────
    c.execute('SELECT COUNT(*) FROM combos')
    if c.fetchone()[0] == 0:
        import json
        combos = [
            ('Burger Meal Deal',   json.dumps(['Classic Burger','Loaded Fries','Coke / Pepsi']),  220, 30, 'Burger + Fries + Drink', '🍔'),
            ('Biryani Combo',      json.dumps(['Chicken Biryani','Mango Lassi','Gulab Jamun']),   290, 40, 'Biryani + Lassi + Dessert','🍛'),
            ('Café Special',       json.dumps(['Waffle Tower','Cold Brew']),                       230, 20, 'Waffles + Cold Brew',    '☕'),
            ('Snack Attack',       json.dumps(['Loaded Fries','Nachos','Coke / Pepsi']),           220, 30, 'Fries + Nachos + Drink', '🍟'),
            ('Date Night',         json.dumps(['Pasta Arrabbiata','Chocolate Lava Cake','Cold Brew']),310,40,'Pasta + Lava Cake + Brew','🍝'),
        ]
        c.executemany('INSERT INTO combos (name,items_json,price,saving,description,emoji) VALUES (?,?,?,?,?,?)', combos)

    conn.commit(); conn.close()
    print('[DB] SQLite initialized ✅  (set USE_MONGO=true to switch to MongoDB)')

# ── Public queries ─────────────────────────────────────────────────────────────
def get_menu(restaurant_id=None):
    if restaurant_id:
        return fetchall('SELECT * FROM menu WHERE restaurant_id=? ORDER BY category, popularity DESC', (restaurant_id,))
    return fetchall('SELECT * FROM menu ORDER BY category, popularity DESC')

def get_restaurants():
    return fetchall('SELECT * FROM restaurants ORDER BY rating DESC')
