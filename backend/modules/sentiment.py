"""sentiment.py"""
import re

KEYWORDS = {
    'sad':     ['sad','unhappy','depressed','upset','down','terrible','awful','crying','heartbroken','bura lag raha','chala bad'],
    'happy':   ['happy','great','excited','wonderful','fantastic','awesome','amazing','cheerful','khush','santhoshanga'],
    'tired':   ['tired','exhausted','sleepy','drained','bored','fatigued','thaka','अलसट'],
    'hungry':  ['hungry','starving','famished','craving','bhookha','aakali vesindi'],
    'stressed':['stressed','anxious','worried','overwhelmed','pressure','tension'],
    'excited': ['excited','hyped','pumped','yay','let\'s go','woohoo'],
}

FOOD_PREFS = {
    'sad':     ['Chocolate Lava Cake','Mac and Cheese','Hot Chocolate','Waffle Tower','Gulab Jamun'],
    'happy':   ['Double Smash Burger','Loaded Fries','Cold Coffee','Nachos'],
    'tired':   ['Masala Chai','Cold Coffee','Protein Bowl','Fruit Smoothie'],
    'hungry':  ['Chicken Biryani','Double Smash Burger','Pasta Arrabbiata'],
    'stressed':['Chocolate Lava Cake','Hot Chocolate','Mango Lassi'],
    'excited': ['Loaded Fries','Nachos','Cold Coffee','Double Smash Burger'],
}

MOOD_MSG = {
    'sad':     "Aww, I'm sorry you're feeling down 😔 Let me suggest some comfort food to cheer you up!",
    'happy':   "Love the energy! 🎉 Here are some fun picks to match your mood!",
    'tired':   "Need a pick-me-up? ⚡ These should help you recharge!",
    'hungry':  "You're hungry! 🍔 Let's fix that right away — here are the best options:",
    'stressed':"Take a deep breath 😌 Good food always helps. Here are some soothing picks:",
    'excited': "Yesss! 🙌 Here are some exciting choices to match your energy!",
}

class SentimentAnalyzer:
    def analyze(self, text):
        t = text.lower()
        scores = {s: sum(1 for kw in kws if re.search(r'\b'+kw+r'\b', t)) for s, kws in KEYWORDS.items()}
        best = max(scores, key=scores.get)
        return best if scores[best] > 0 else 'neutral'

    def get_response(self, sentiment):
        return MOOD_MSG.get(sentiment, "Here are some great options for you!")

    def get_food_preferences(self, sentiment):
        return FOOD_PREFS.get(sentiment, [])
