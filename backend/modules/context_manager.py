"""context_manager.py"""

class ContextManager:

    def __init__(self):
        self._store = {}   # keyed by user_id

    def get_context(self, user_id):
        if user_id not in self._store:
            self._store[user_id] = {}
        return self._store[user_id]

    def update(self, user_id, user_text, result):

        ctx = self.get_context(user_id)

        # If result is None, do nothing
        if not result:
            return

        # Handle items
        if 'items' in result:
            ctx['pending_items'] = result['items']

        # Handle action
        if result.get('action') in ('order_confirmed', 'order_created', 'order_cancelled'):
            ctx.clear()

    def clear(self, user_id):
        self._store[user_id] = {}