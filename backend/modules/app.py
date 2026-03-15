"""
AI-VAOM v3 — Flask Backend
Full REST API: Auth, Orders, Menu, AI Commands, Bill, Combos
MongoDB-ready: swap modules/database.py adapter when Kaggle DB is ready.
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
import threading, time, os, jwt, datetime

load_dotenv()

from modules.database   import init_db, get_menu, get_restaurants
from modules.nlp_engine import process_command
from modules.order_manager import OrderManager
from modules.recommendation import RecommendationEngine
from modules.sentiment  import SentimentAnalyzer
from modules.context_manager import ContextManager
from modules.auth       import register_user, login_user, get_user_by_id
from modules.combo      import ComboEngine
from modules.billing    import BillingEngine
from modules.translator import detect_language, translate_to_english, translate_response


app  = Flask(__name__)
CORS(app, origins=os.getenv('CORS_ORIGIN', 'http://localhost:5173'))

SECRET_KEY = os.getenv('SECRET_KEY', 'vaom-secret-2025')

# ── Singletons ────────────────────────────────────────────────────────────────
order_manager = OrderManager()
recommender   = RecommendationEngine()
sentiment_ai  = SentimentAnalyzer()
ctx_manager   = ContextManager()
combo_engine  = ComboEngine()
billing       = BillingEngine()

# ── Auto-progress orders (1 min to Delivered) ─────────────────────────────────
def _auto_progress():
    while True:
        time.sleep(5)   # check every 5s; each stage advances only after its own timer expires
        try: order_manager.auto_progress()
        except Exception as e: print(f"[AutoProgress] {e}")

threading.Thread(target=_auto_progress, daemon=True).start()

# ── JWT helpers ───────────────────────────────────────────────────────────────
def make_token(user_id):
    payload = {
        'user_id': user_id,
        'exp': datetime.datetime.utcnow() + datetime.timedelta(days=7)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm='HS256')

def decode_token(token):
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
    except Exception:
        return None

def require_auth(f):
    from functools import wraps
    @wraps(f)
    def wrapper(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        data  = decode_token(token)
        if not data:
            return jsonify({'error': 'Unauthorized'}), 401
        request.user_id = data['user_id']
        return f(*args, **kwargs)
    return wrapper

# ══════════════════════════════════════════════
#  AUTH
# ══════════════════════════════════════════════
@app.route('/api/auth/register', methods=['POST'])
def register():
    d = request.json or {}
    name     = d.get('name','').strip()
    email    = d.get('email','').strip().lower()
    password = d.get('password','')
    phone    = d.get('phone','').strip()
    if not all([name, email, password]):
        return jsonify({'error': 'Name, email and password required'}), 400
    result = register_user(name, email, password, phone)
    if result.get('error'):
        return jsonify(result), 409
    token = make_token(result['user_id'])
    return jsonify({'token': token, 'user': result['user']})

@app.route('/api/auth/login', methods=['POST'])
def login():
    d = request.json or {}
    email    = d.get('email','').strip().lower()
    password = d.get('password','')
    result   = login_user(email, password)
    if result.get('error'):
        return jsonify(result), 401
    token = make_token(result['user_id'])
    return jsonify({'token': token, 'user': result['user']})

@app.route('/api/auth/me', methods=['GET'])
@require_auth
def me():
    user = get_user_by_id(request.user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    return jsonify(user)

# ══════════════════════════════════════════════
#  MENU & RESTAURANTS
# ══════════════════════════════════════════════
@app.route('/api/menu', methods=['GET'])
def menu():
    restaurant_id = request.args.get('restaurant_id')
    lang          = request.args.get('lang', 'en')
    items         = get_menu(restaurant_id)
    if lang != 'en':
        for item in items:
            item['item_name']   = translate_text(item['item_name'],   lang)
            item['description'] = translate_text(item['description'], lang)
    return jsonify(items)

@app.route('/api/restaurants', methods=['GET'])
def restaurants():
    return jsonify(get_restaurants())

# ══════════════════════════════════════════════
#  AI COMMAND (voice / text)
# ══════════════════════════════════════════════
@app.route('/api/command', methods=['POST'])
@require_auth
def handle_command():
    d    = request.json or {}
    text = d.get('text', '').strip()
    lang = d.get('lang', 'en')
    restaurant_id = d.get('restaurant_id')

    if not text:
        return jsonify({'response': 'Say something!', 'action': 'none'})

    # Translate to English for NLP if needed
    text_en = translate_text(text, 'en', source=lang) if lang != 'en' else text

    context = ctx_manager.get_context(request.user_id)
    context['restaurant_id'] = restaurant_id
    context['user_id']       = request.user_id

    result = process_command(text_en, context, order_manager, recommender, sentiment_ai, combo_engine, request.user_id)
    ctx_manager.update(request.user_id, text_en, result)

    # Translate response back if needed
    if lang != 'en':
        result['response'] = translate_text(result['response'], lang)

    return jsonify(result)

# ══════════════════════════════════════════════
#  ORDERS
# ══════════════════════════════════════════════
@app.route('/api/orders', methods=['GET'])
@require_auth
def get_orders():
    return jsonify(order_manager.get_user_orders(request.user_id))

@app.route('/api/orders', methods=['POST'])
@require_auth
def create_order():
    d = request.json or {}
    items         = d.get('items', [])          # [{item_name, quantity, customizations}]
    restaurant_id = d.get('restaurant_id')
    payment_method = d.get('payment_method', 'cash')

    if not items:
        return jsonify({'error': 'No items'}), 400

    order = order_manager.create_multi_order(request.user_id, items, restaurant_id, payment_method)
    bill  = billing.generate(order)
    return jsonify({'order': order, 'bill': bill})

@app.route('/api/orders/<int:order_id>', methods=['GET'])
@require_auth
def get_order(order_id):
    order = order_manager.get_order(order_id, request.user_id)
    if not order:
        return jsonify({'error': 'Not found'}), 404
    return jsonify(order)

@app.route('/api/orders/<int:order_id>/cancel', methods=['POST'])
@require_auth
def cancel_order(order_id):
    result = order_manager.cancel_order(order_id, request.user_id)
    return jsonify(result)

@app.route('/api/orders/<int:order_id>/bill', methods=['GET'])
@require_auth
def get_bill(order_id):
    order = order_manager.get_order(order_id, request.user_id)
    if not order:
        return jsonify({'error': 'Not found'}), 404
    return jsonify(billing.generate(order))

@app.route('/api/history', methods=['GET'])
@require_auth
def get_history():
    return jsonify(order_manager.get_history(request.user_id))

# ══════════════════════════════════════════════
#  COMBOS & RECOMMENDATIONS
# ══════════════════════════════════════════════
@app.route('/api/combos', methods=['GET'])
def get_combos():
    return jsonify(combo_engine.get_all_combos())

@app.route('/api/recommend', methods=['GET'])
@require_auth
def recommend():
    mood   = request.args.get('mood', 'neutral')
    budget = request.args.get('budget')
    lang   = request.args.get('lang', 'en')
    recs   = recommender.get_ai_recommendations(request.user_id, mood, int(budget) if budget else None)
    return jsonify(recs)

# ══════════════════════════════════════════════
#  HEALTH
# ══════════════════════════════════════════════
@app.route('/api/health')
def health():
    return jsonify({'status': 'ok', 'service': 'AI-VAOM v3'})

# ══════════════════════════════════════════════
#  ENTRY
# ══════════════════════════════════════════════
if __name__ == '__main__':
    init_db()
if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)



