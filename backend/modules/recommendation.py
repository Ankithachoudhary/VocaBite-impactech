"""recommendation.py — AI-powered recommendation engine."""
from modules.database import fetchall, fetchone

MOOD_FOODS = {
    'sad':    ['Chocolate Lava Cake','Mac and Cheese','Hot Chocolate','Waffle Tower','Gulab Jamun'],
    'happy':  ['Double Smash Burger','Loaded Fries','Fruit Smoothie','Nachos','Cold Brew'],
    'tired':  ['Masala Chai','Cold Coffee','Protein Bowl','Energy Wrap','Fruit Smoothie'],
    'hungry': ['Chicken Biryani','Double Smash Burger','Pasta Arrabbiata','Chicken Tikka'],
    'stressed':['Chocolate Lava Cake','Hot Chocolate','Mango Lassi','Gulab Jamun'],
    'excited': ['Loaded Fries','Nachos','Cold Coffee','Double Smash Burger'],
}

class RecommendationEngine:

    def get_all(self):
        return fetchall('SELECT * FROM menu ORDER BY category, popularity DESC')

    def get_popular(self, limit=4):
        return fetchall('SELECT * FROM menu ORDER BY popularity DESC LIMIT ?', (limit,))

    def get_by_price(self, max_price, category=None, limit=4):
        if category:
            return fetchall('SELECT * FROM menu WHERE price<=? AND category=? ORDER BY popularity DESC LIMIT ?',
                          (max_price, category, limit))
        return fetchall('SELECT * FROM menu WHERE price<=? ORDER BY popularity DESC LIMIT ?', (max_price, limit))

    def get_by_category(self, category, limit=4):
        return fetchall('SELECT * FROM menu WHERE category=? ORDER BY popularity DESC LIMIT ?', (category, limit))

    def get_by_names(self, names, limit=4):
        results = []
        for name in names:
            row = fetchone('SELECT * FROM menu WHERE item_name=?', (name,))
            if row: results.append(row)
        return results[:limit]

    def get_by_name_hints(self, hints, limit=4):
        results = []
        for hint in hints:
            rows = fetchall('SELECT * FROM menu WHERE LOWER(item_name) LIKE ?', (f'%{hint}%',))
            results.extend(rows)
        seen = set(); unique = []
        for r in results:
            if r['item_name'] not in seen:
                seen.add(r['item_name']); unique.append(r)
        return unique[:limit]

    def get_ai_recommendations(self, user_id, mood='neutral', budget=None, limit=4):
        """AI scoring: combines popularity + mood match + user history + budget."""
        query = 'SELECT * FROM menu'
        params = []
        if budget:
            query += ' WHERE price <= ?'; params.append(budget)
        rows = fetchall(query + ' ORDER BY popularity DESC', params)

        # Get user history for personalization
        history = fetchall('SELECT item_name, SUM(quantity) as total FROM order_history WHERE user_id=? GROUP BY item_name',
                          (user_id,)) if user_id else []
        hist_map = {h['item_name']: h['total'] for h in history}

        mood_items = MOOD_FOODS.get(mood, [])

        def score(item):
            s = item['popularity'] * 10
            if item['item_name'] in mood_items: s += 30
            if item['item_name'] in hist_map:   s += hist_map[item['item_name']] * 5
            return s

        rows.sort(key=score, reverse=True)
        return rows[:limit]

    def get_emoji(self, item_name):
        row = fetchone('SELECT emoji FROM menu WHERE item_name=?', (item_name,))
        return row['emoji'] if row else '🍽️'
