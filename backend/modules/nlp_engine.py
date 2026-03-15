"""nlp_engine.py — AI command processor with multi-item, context, sentiment, combos."""
import re, random, json
from modules.database import fetchall

from modules.translator import detect_language, translate_to_english, translate_response

NUMBER_WORDS = {
    # English
    'one':1,'a':1,'an':1,'two':2,'three':3,'four':4,'five':5,
    'six':6,'seven':7,'eight':8,'nine':9,'ten':10,'couple':2,'few':3,

    # Hindi
    'ek':1,'do':2,'teen':3,'char':4,'paanch':5,

    # Telugu words
    'okati':1,'rendu':2,'mudu':3,'nalugu':4,'aidu':5,

    # Telugu script
    'ఒకటి':1,
    'రెండు':2,
    'మూడు':3,
    'నాలుగు':4,
    'ఐదు':5
}


ITEM_ALIASES = {
    'burger': 'Classic Burger','classic burger':'Classic Burger',
    'smash burger':'Double Smash Burger','double burger':'Double Smash Burger',
    'chicken burger':'Chicken Burger','veggie burger':'Veggie Burger','veg burger':'Veggie Burger',
    'sandwich':'Club Sandwich','club':'Club Sandwich','wrap':'Shawarma Wrap','shawarma':'Shawarma Wrap',
    'biryani':'Chicken Biryani','chicken biryani':'Chicken Biryani','veg biryani':'Veg Biryani',
    'mac':'Mac and Cheese','mac and cheese':'Mac and Cheese',
    'tikka':'Chicken Tikka','chicken tikka':'Chicken Tikka',
    'pasta':'Pasta Arrabbiata','arrabbiata':'Pasta Arrabbiata',
    'bowl':'Protein Bowl','protein bowl':'Protein Bowl',
    'fries':'Loaded Fries','loaded fries':'Loaded Fries','plain fries':'Plain Fries',
    'garlic bread':'Cheesy Garlic Bread','nachos':'Nachos','onion rings':'Onion Rings',
    'soup':'Soup of the Day',
    'lava cake':'Chocolate Lava Cake','chocolate cake':'Chocolate Lava Cake','lava':'Chocolate Lava Cake',
    'waffle':'Waffle Tower','waffles':'Waffle Tower',
    'gulab jamun':'Gulab Jamun','gulab':'Gulab Jamun',
    'ice cream':'Ice Cream (2 scoops)','icecream':'Ice Cream (2 scoops)',
    'cold brew':'Cold Brew','lassi':'Mango Lassi','mango lassi':'Mango Lassi',
    'chai':'Masala Chai','masala chai':'Masala Chai','tea':'Masala Chai',
    'hot chocolate':'Hot Chocolate','watermelon':'Watermelon Juice',
    'smoothie':'Fruit Smoothie','cold coffee':'Cold Coffee','iced coffee':'Cold Coffee',
    'coke':'Coke / Pepsi','pepsi':'Coke / Pepsi','soda':'Coke / Pepsi',
}
ITEM_ALIASES.update({

    # Telugu words
    'బర్గర్': 'Classic Burger',
    'బర్గర్లు': 'Classic Burger',

    'బిర్యాని': 'Chicken Biryani',
    'చికెన్ బిర్యాని': 'Chicken Biryani',

    'ఫ్రైస్': 'Loaded Fries',
    'ఫ్రైస్ కావాలి': 'Loaded Fries',

    'కోల్డ్ కాఫీ': 'Cold Coffee',

    'లస్సీ': 'Mango Lassi',

    'చాయ్': 'Masala Chai',

    'కేక్': 'Chocolate Lava Cake',

    'ఐస్ క్రీమ్': 'Ice Cream (2 scoops)'

})


SMALL_TALK = {
    r'how are you|how\'?s it going|you good': [
        "Doing great! More importantly — hungry? Let's get you something good 😊",
        "Always good when there's food to order! What are you feeling today?",
    ],
    r'what\'?s your name|who are you|are you (a bot|ai)': [
        "I'm VAOM — your AI food buddy! Talk to me naturally 🤙",
        "Call me VAOM! Voice-powered food AI. No robot-speak required.",
    ],
    r'thank|thanks|ty|cheers': [
        "Always! 😊 Anything else you want?",
        "Happy to help! Enjoy your food 🍽️",
    ],
}

def check_small_talk(text):
    for pattern, responses in SMALL_TALK.items():
        if re.search(pattern, text.lower()):
            return random.choice(responses)
    return None

def detect_intent(text, context):
    t = text.lower().strip()
    if re.search(r'\b(yes|yeah|yep|sure|ok|okay|go ahead|haan|avunu|definitely)\b', t) and context.get('pending_action'):
        return 'yes'
    if re.search(r'\b(no|nope|nah|cancel|ledu|nahi)\b', t) and context.get('pending_action'):
        return 'no'
    if re.search(r're.?order|order again|same as (before|last)|usual', t): return 'reorder'
    if re.search(r'cancel|remove.*order|cancel karo|cancel cheyyi|రద్దు చేయి|ఆర్డర్ రద్దు', t):
     return 'cancel_order'

    if re.search(r'track|where.*order|status|entha sepy|ఎక్కడ ఉంది|స్టేటస్', t):
     return 'track_order'

    if re.search(r'change.*to\s+\d+|make it\s+\d+|update.*order|modify|badlo', t): return 'modify_order'
    if re.search(r'suggest|recommend|what.*good|surprise me|under\s*[₹rs]?\s*\d+|cheap|budget|popular|best|kya acha|enti bagundi', t): return 'recommend'
    if re.search(r'combo|meal deal|bundle|package|special', t): return 'combo'
    if re.search(r'bill|total|how much|kitna|charge|payment|pay|summary', t): return 'bill'
    if re.search(r'menu|show.*options|menu chupao|menu chupinchu|మెను చూపించు', t):
        return 'show_menu'

    if re.search(r'help|what can you do|how.*work', t): return 'help'
    if re.search(r'^(hi+|hello|hey|hola|namaste|namaskar|bangaru)\b', t): return 'greeting'
    if re.search(r'(i want|order|get me|chahiye|kavali|కావాలి|ఇవ్వు|ఆర్డర్)', t):
        return 'create_order'

    if extract_items_multi(t): return 'create_order'
    return 'unknown'

def extract_items_multi(text):
    """Extract multiple items from one command e.g. '2 burgers and 1 coke'."""
    t = text.lower()
    results = []
    # Split by 'and', ',', 'also', 'plus', 'with', 'aur', 'mariyu'
    parts = re.split(r'\b(and|,|also|plus|aur|mariyu|with)\b', t)
    for part in parts:
        part = part.strip()
        if not part or part in ('and','also','plus','aur','mariyu','with',','): continue
        item = _extract_single_item(part)
        if item:
            qty = _extract_qty(part)
            results.append({'item_name': item, 'quantity': qty, 'customizations': []})
    return results if results else None

def _extract_single_item(text):
    t = text.lower()
    for alias in sorted(ITEM_ALIASES.keys(), key=len, reverse=True):
        if alias in t:
            return ITEM_ALIASES[alias]
    rows = fetchall('SELECT item_name FROM menu')
    for row in sorted(rows, key=lambda r: len(r['item_name']), reverse=True):
        if row['item_name'].lower() in t:
            return row['item_name']
    return None

def _extract_qty(text):
    t = text.lower()
    m = re.search(r'\b(\d+)\b', t)
    if m: return int(m.group(1))
    for word, val in sorted(NUMBER_WORDS.items(), key=lambda x: len(x[0]), reverse=True):
        if re.search(r'\b' + re.escape(word) + r'\b', t):
            return val
    return 1

def extract_price_limit(text):
    m = re.search(r'(?:under|below|less than|upto?|within|max|around|se kam|lo)\s*[₹rs.\s]*(\d+)', text.lower())
    return int(m.group(1)) if m else None

def extract_customizations(text):
    """
    Pick out customization keywords from text.
    Handles both full phrases AND standalone words like 'extra cheese', 'cheese', 'garlic'.
    """
    t = text.lower().strip()
    customs = []
    # No onions Telugu
    if re.search(r'ఉల్లిపాయ లేదు|ఉల్లిపాయ వద్దు', t):
        customs.append('No Onions')

# Extra cheese Telugu
    if re.search(r'చీజ్ ఎక్కువ|extra cheese', t):
        customs.append('Extra Cheese +₹20')


    # Extra cheese — catches: "extra cheese", "cheese", "add cheese", "cheesy"
    if re.search(r'(extra\s+)?chees(e|y)|add cheese', t):
        customs.append('Extra Cheese +₹20')

    # Extra patty
    if re.search(r'extra\s+patty|double\s+patty|extra\s+meat', t):
        customs.append('Extra Patty +₹40')

    # No onions — catches: "no onion", "without onion", "remove onion"
    if re.search(r'no\s+onion|without\s+onion|remove\s+onion|onion\s+(nahi|వద్దు)', t):
        customs.append('No Onions')

    # Jalapeños — catches: "jalapeno", "jalapeño", "make it spicy", "add spice"
    if re.search(r'jalape[nñ]o|make.*spic(y|ier)|add.*spic(e|y)|spicy please', t):
        customs.append('Jalapeños +₹15')

    # Garlic sauce — catches: "garlic", "garlic sauce", "add garlic"
    if re.search(r'garlic(\s+sauce)?|add garlic', t):
        customs.append('Garlic Sauce +₹10')

    # Extra gravy
    if re.search(r'extra\s+gravy|more\s+gravy', t):
        customs.append('Extra Gravy +₹20')

    # Less spicy — catches: "less spicy", "not spicy", "mild", "no spice"
    if re.search(r'less\s+spic(y|e)|not\s+spic(y|e)|mild|no\s+spice|light\s+spice', t):
        customs.append('Less Spicy')

    # Extra crispy
    if re.search(r'(extra|very|more)\s+crisp(y)?|crispier', t):
        customs.append('Extra Crispy')

    # Extra cream
    if re.search(r'extra\s+cream|more\s+cream|add\s+cream', t):
        customs.append('Extra Cream +₹15')

    # No sugar
    if re.search(r'no\s+sugar|without\s+sugar|sugar\s+free|sugar\s+(nahi|వద్దు)', t):
        customs.append('No Sugar')

    # Less sugar
    if re.search(r'less\s+sugar|low\s+sugar|less\s+sweet', t):
        customs.append('Less Sugar')

    # No ice
    if re.search(r'no\s+ice|without\s+ice|ice\s+(nahi|వద్దు)', t):
        customs.append('No Ice')

    # Extra spicy (separate from jalapeño)
    if re.search(r'extra\s+spic(y|e)|very\s+spicy|bahut\s+tikh(a|i)', t):
        if 'Jalapeños +₹15' not in customs:
            customs.append('Jalapeños +₹15')

    return customs

def process_command(text, context, order_manager, recommender, sentiment_ai, combo_engine, user_id):

    # Detect language
    lang = detect_language(text)

    # Translate Telugu → English
    text = translate_to_english(text)

    t        = text.lower().strip()
    sentiment= sentiment_ai.analyze(text)
    intent   = detect_intent(text, context)


def reply(msg, action='none', **kw):

    # Translate response back to Telugu if needed
    msg = translate_response(msg, lang)

    return {
        'response': msg,
        'action': action,
        'sentiment': sentiment,
        **kw
    }



    # Small talk
    st = check_small_talk(text)
    if st and intent in ('unknown','greeting'): return reply(st, 'chitchat')

    # ── GREETING ───────────────────────────────────────────────────────────────
    if intent == 'greeting':
        return reply(
            "Hey! 👋 I'm VAOM, your AI food buddy. Say things like:\n"
            "• 'Order 2 burgers and 1 coke'\n"
            "• 'Suggest something under ₹150'\n"
            "• 'Show me combos'\n"
            "• 'Track my order'\n"
            "You can also speak in Hindi or Telugu! 🎤",
            'greeting'
        )

    # ── HELP ──────────────────────────────────────────────────────────────────
    if intent == 'help':
        return reply(
            "I understand natural speech in English, Hindi & Telugu! 🌐\n\n"
            "Try:\n• 'Order 2 burgers with extra cheese'\n"
            "• 'Suggest something spicy under ₹200'\n"
            "• 'Show me combos'\n• 'Track my order'\n"
            "• 'Cancel my order'\n• 'Show my bill'",
            'help'
        )

    # ── If user is in ask_customizations state and typed a customization directly ──
    # (e.g. they say "extra cheese" instead of "yes" first)
    if context.get('pending_action') == 'ask_customizations':
        customs = extract_customizations(text)
        if customs:
            # They answered the customization question directly — treat as awaiting_customizations
            items = context.get('pending_items', [])
            if items:
                for item in items:
                    item['customizations'] = customs
            context['pending_items']  = items
            context['pending_action'] = 'awaiting_payment'
            added = ', '.join(customs)
            return reply(
                f"Got it! ✅ Added: {added}\n\n"
                "How would you like to pay?\n💵 Cash on Delivery\n📱 UPI",
                'ask_payment', items=items
            )

    # ── YES ───────────────────────────────────────────────────────────────────
    if intent == 'yes':
        pa = context.get('pending_action')
        if pa == 'ask_customizations':
            # User said yes to customizations — ask which ones
            context['pending_action'] = 'awaiting_customizations'
            item = context.get('pending_items', [{}])[0].get('item_name','your item')
            return reply(
                f"What customizations for {item}? You can say:\n"
                "• Extra cheese  • No onions  • Jalapeños\n"
                "• Garlic sauce  • Extra patty  • Less spicy\n"
                "• Extra crispy  • No sugar  • No ice\n\n"
                "Just say what you want! (e.g. 'extra cheese and no onions')",
                'ask_customizations'
            )
        if pa == 'confirm_order':
            items  = context.get('pending_items', [])
            rest_id= context.get('restaurant_id')
            context['pending_action'] = 'awaiting_payment'
            return reply(
                "How would you like to pay?\n💵 Cash on Delivery\n📱 UPI",
                'ask_payment',
                items=items
            )
        if pa == 'reorder_confirm':
            item = context.get('reorder_item')
            if item:
                order = order_manager.create_order(user_id, item, 1, context.get('restaurant_id'))
                context.clear()
                return reply(f"Done! Reordered {item} 🎉 Order #{order['order_id']} is Pending.", 'order_created', order=order)
        if pa == 'suggest_menu':
            recs = recommender.get_popular()
            context['suggestions'] = recs; context['pending_action'] = 'awaiting_order'
            return reply("Here are my top picks:", 'recommend', items=recs)
        return reply("Sure! What would you like to do?", 'clarify')

    # ── NO ────────────────────────────────────────────────────────────────────
    if intent == 'no':
        if context.get('pending_action') == 'ask_customizations':
            # Skip customizations, confirm order
            items   = context.get('pending_items', [])
            context['pending_action'] = 'awaiting_payment'
            return reply("How would you like to pay?\n💵 Cash on Delivery\n📱 UPI", 'ask_payment', items=items)
        context.clear()
        return reply("No worries! Just say the word when you're ready 😊", 'none')

    # ── AWAITING CUSTOMIZATIONS (must be checked BEFORE intent detection) ────────
    if context.get('pending_action') == 'awaiting_customizations':
        customs = extract_customizations(text)
        items   = context.get('pending_items', [])

        # Apply customizations to ALL items or just first
        if items:
            for item in items:
                if customs:
                    item['customizations'] = customs

        context['pending_items']  = items
        context['pending_action'] = 'awaiting_payment'

        added = ', '.join(customs) if customs else 'no extras'
        return reply(
            f"Got it! ✅ Added: {added}\n\n"
            "How would you like to pay?\n💵 Cash on Delivery\n📱 UPI",
            'ask_payment', items=items
        )

    # ── PAYMENT SELECTION (must be checked BEFORE intent detection) ───────────
    if context.get('pending_action') == 'awaiting_payment':
        method = 'upi' if re.search(r'upi|gpay|phonepe|paytm|google pay|online', t) else 'cash'
        items  = context.get('pending_items', [])
        rest_id= context.get('restaurant_id')
        order  = order_manager.create_multi_order(user_id, items, rest_id, method)
        from modules.billing import BillingEngine
        bill = BillingEngine().generate(order)
        context.clear()
        icon = '📱' if method == 'upi' else '💵'
        return reply(
            f"Order #{order['order_id']} confirmed! {icon} Payment: {method.upper()}\n"
            f"Total: ₹{bill['total']} • ETA: ~3-4 min",
            'order_confirmed', order=order, bill=bill
        )

    # ── "Order that/it" ───────────────────────────────────────────────────────
    if re.search(r'\border (that|it|those|them)\b', t):
        sug = context.get('suggestions', [])
        if sug:
            item = sug[0]
            context['pending_items']  = [{'item_name': item['item_name'], 'quantity': 1, 'customizations': []}]
            context['pending_action'] = 'ask_customizations'
            return reply(
                f"Great choice — {item.get('emoji','')} {item['item_name']}!\n"
                "Would you like any customizations? (Extra cheese, No onions etc.)",
                'ask_customizations'
            )

    # ── CREATE ORDER ──────────────────────────────────────────────────────────
    if intent == 'create_order':
        multi = extract_items_multi(text)
        if multi:
            customs = extract_customizations(text)
            if customs and multi: multi[0]['customizations'] = customs

            # Check if customization question already answered
            if customs or re.search(r'no (onion|cheese|extra)|plain|normal|simple', t):
                # go straight to payment
                context['pending_items']    = multi
                context['pending_action']   = 'awaiting_payment'
                names = ', '.join([f"{m['quantity']}× {m['item_name']}" for m in multi])
                return reply(
                    f"Added to cart: {names}\nHow would you like to pay?\n💵 Cash on Delivery\n📱 UPI",
                    'ask_payment', items=multi
                )
            else:
                context['pending_items']  = multi
                context['pending_action'] = 'ask_customizations'
                first = multi[0]['item_name']
                names = ', '.join([f"{m['quantity']}× {m['item_name']}" for m in multi])
                return reply(
                    f"Adding: {names} 🛒\nWould you like any customizations for {first}?\n"
                    "(Extra cheese, No onions, Jalapeños, Garlic sauce etc.)\nSay 'no' to skip.",
                    'ask_customizations', items=multi
                )
        else:
            context['pending_action'] = 'awaiting_item'
            return reply(
                "What would you like to order? Try: 'burger', 'biryani', 'lava cake'... "
                "or 'suggest something' and I'll pick for you! 😊", 'clarify'
            )

    # ── TRACK ─────────────────────────────────────────────────────────────────
    if intent == 'track_order':
        order = order_manager.get_latest_order(user_id)
        if order:
            emojis = {'Pending':'⏳','Confirmed':'✅','Preparing':'👨‍🍳','Out for Delivery':'🛵','Delivered':'🎉'}
            em = emojis.get(order['status'], '📦')
            items_str = ', '.join([f"{i['quantity']}× {i['item_name']}" for i in order['items']])
            return reply(
                f"Order #{order['order_id']}: {items_str}\n{em} Status: {order['status']}",
                'track_order', order=order
            )
        return reply("No active orders right now! Want to place one? 😊", 'none')

    # ── CANCEL ────────────────────────────────────────────────────────────────
    if intent == 'cancel_order':
        # Try to find the most recent cancellable order
        order = order_manager.get_latest_any_order(user_id)
        if not order:
            # Also check if there's a recently placed order that might already be delivered
            return reply("No active order found to cancel. If your order was already delivered, cancellation isn't possible.", 'none')

        result = order_manager.cancel_order(order['order_id'], user_id)
        if result['success']:
            items_str = ', '.join([f"{i['quantity']}× {i['item_name']}" for i in order['items']])
            return reply(
                f"Order #{order['order_id']} cancelled ✅\n"
                f"Items: {items_str}\n"
                f"{result['message']}",
                'order_cancelled', refund=result.get('refund', 0)
            )
        return reply(f"❌ {result['message']}", 'none')

    # ── MODIFY ────────────────────────────────────────────────────────────────
    if intent == 'modify_order':
        qty   = _extract_qty(text)
        order = order_manager.get_latest_order(user_id)
        if order:
            order_manager.modify_order(order['order_id'], user_id, qty)
            return reply(f"Updated Order #{order['order_id']} quantity to {qty} ✏️", 'order_modified')
        return reply("No active order to modify!", 'none')

    # ── BILL ──────────────────────────────────────────────────────────────────
    if intent == 'bill':
        order = order_manager.get_latest_order(user_id)
        if not order:
            rows = fetchall("SELECT * FROM orders WHERE user_id=? ORDER BY order_id DESC LIMIT 1", (user_id,))
            if rows:
                import json as _json
                order = rows[0]; order['items'] = _json.loads(order['items_json'])
        if order:
            from modules.billing import BillingEngine
            bill = BillingEngine().generate(order)
            return reply(
                f"Bill Summary for Order #{order['order_id']}:\n"
                f"Subtotal: ₹{bill['subtotal']}\n"
                f"Taxes (5%): ₹{bill['tax']}\n"
                f"Delivery: ₹{bill['delivery_fee']}\n"
                f"Total: ₹{bill['total']}",
                'show_bill', bill=bill, order=order
            )
        return reply("No recent order found to show bill for.", 'none')

    # ── COMBO ─────────────────────────────────────────────────────────────────
    if intent == 'combo':
        combos = combo_engine.get_all_combos()
        context['pending_action'] = 'awaiting_combo_select'
        return reply("Here are our smart combos — great savings! 🍱", 'show_combos', combos=combos)

    # ── RECOMMEND ─────────────────────────────────────────────────────────────
    if intent == 'recommend':
        price_limit = extract_price_limit(text)
        cat = None
        if any(w in t for w in ['drink','beverage']): cat = 'drinks'
        elif any(w in t for w in ['dessert','sweet','mithai','teepi']): cat = 'desserts'
        elif any(w in t for w in ['snack','side','light','quick']): cat = 'sides'
        elif any(w in t for w in ['main','meal','heavy','lunch','dinner','khana']): cat = 'mains'

        if price_limit: recs = recommender.get_by_price(price_limit, cat)
        elif cat:       recs = recommender.get_by_category(cat)
        else:           recs = recommender.get_ai_recommendations(user_id, sentiment)

        if recs:
            context['suggestions'] = recs; context['pending_action'] = 'awaiting_order'
            return reply(
                random.choice(["Here's what I'd go for:", "My picks for you:", "Ooh, try these:"]),
                'recommend', items=recs
            )
        return reply("Here are our bestsellers!", 'recommend', items=recommender.get_popular())

    # ── REORDER ───────────────────────────────────────────────────────────────
    if intent == 'reorder':
        fav = order_manager.get_most_ordered(user_id)
        if fav:
            context['pending_action'] = 'reorder_confirm'; context['reorder_item'] = fav
            return reply(f"Want to reorder your favourite — {fav}? 😋 Say yes!", 'reorder_confirm')
        return reply("No order history yet! What would you like to try?", 'none')

    # ── SHOW MENU ─────────────────────────────────────────────────────────────
    if intent == 'show_menu':
        recs = recommender.get_all()
        return reply("Here's our full menu! Tap any item to order 🍽️", 'show_menu', items=recs)

    # ── SENTIMENT HANDLING ────────────────────────────────────────────────────
    if sentiment != 'neutral':
        food_prefs = sentiment_ai.get_food_preferences(sentiment)
        mood_msg   = sentiment_ai.get_response(sentiment)
        if food_prefs:
            recs = recommender.get_by_names(food_prefs)
            if recs:
                context['suggestions'] = recs; context['pending_action'] = 'awaiting_order'
                return reply(mood_msg, 'sentiment_response', items=recs[:4])
        return reply(mood_msg, 'sentiment_response')

    # ── AWAITING ITEM ─────────────────────────────────────────────────────────
    if context.get('pending_action') == 'awaiting_item':
        multi = extract_items_multi(text)
        if multi:
            context['pending_items']  = multi
            context['pending_action'] = 'ask_customizations'
            names = ', '.join([f"{m['quantity']}× {m['item_name']}" for m in multi])
            return reply(
                f"Adding: {names} 🛒\nWant any customizations? (say 'no' to skip)",
                'ask_customizations', items=multi
            )

    # ── UNKNOWN ───────────────────────────────────────────────────────────────
    return reply(
        random.choice([
            "Hmm, I'm not sure 🤔 Try: 'Order a burger', 'Show combos', or 'Track my order'",
            "Didn't quite catch that! Say 'order biryani' or 'suggest something spicy' 😊",
            "Not sure I got that! Try: 'What's good under ₹150?' or 'Show me the menu' 🍽️",
        ]), 'unknown'
    )
import re, random, json
from modules.database import fetchall
from modules.translator import detect_language, translate_to_english, translate_response
