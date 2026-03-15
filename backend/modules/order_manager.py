"""order_manager.py — Full order lifecycle management."""
import json
from modules.database import fetchall, fetchone, execute, get_connection

STATUS_FLOW = ['Pending', 'Confirmed', 'Preparing', 'Out for Delivery', 'Delivered']

# How many seconds each stage lasts before moving to the next one.
# Total journey: 20+20+25+20 = 85 seconds (~1.5 min) — plenty of time to cancel.
# Cancellable stages: Pending + Confirmed + Preparing (~65 seconds window).
STAGE_DURATION = {
    'Pending':          20,
    'Confirmed':        20,
    'Preparing':        25,
    'Out for Delivery': 20,
}


class OrderManager:

    def create_multi_order(self, user_id, items, restaurant_id=None, payment_method='cash'):
        """Create a single order with multiple items."""
        total = 0
        history_entries = []
        for item in items:
            price_row  = fetchone('SELECT price FROM menu WHERE item_name=?', (item['item_name'],))
            item_price = price_row['price'] if price_row else 0
            qty        = item.get('quantity', 1)
            import re
            for c in item.get('customizations', []):
                m = re.search(r'\+₹(\d+)', c)
                if m: item_price += int(m.group(1))
            total += item_price * qty
            history_entries.append((user_id, item['item_name'], qty))

        order_id = execute(
            '''INSERT INTO orders
               (user_id, restaurant_id, items_json, status, payment_method, total_amount, status_updated_at)
               VALUES (?,?,?,?,?,?, CURRENT_TIMESTAMP)''',
            (user_id, restaurant_id, json.dumps(items), 'Pending', payment_method, total)
        )
        for entry in history_entries:
            execute('INSERT INTO order_history (user_id,item_name,quantity) VALUES (?,?,?)', entry)

        return self.get_order(order_id, user_id)

    def create_order(self, user_id, item_name, quantity=1, restaurant_id=None, customizations=None):
        """Convenience: single item order."""
        items = [{'item_name': item_name, 'quantity': quantity, 'customizations': customizations or []}]
        return self.create_multi_order(user_id, items, restaurant_id)

    def get_order(self, order_id, user_id=None):
        if user_id:
            row = fetchone('SELECT * FROM orders WHERE order_id=? AND user_id=?', (order_id, user_id))
        else:
            row = fetchone('SELECT * FROM orders WHERE order_id=?', (order_id,))
        if not row: return None
        row['items'] = json.loads(row['items_json'])
        return row

    def get_user_orders(self, user_id):
        rows = fetchall(
            "SELECT * FROM orders WHERE user_id=? AND status!='Cancelled' ORDER BY order_id DESC",
            (user_id,)
        )
        for r in rows:
            r['items'] = json.loads(r['items_json'])
        return rows

    def get_latest_order(self, user_id):
        """Returns the most recent non-cancelled, non-delivered order."""
        row = fetchone(
            "SELECT * FROM orders WHERE user_id=? AND status NOT IN ('Cancelled','Delivered') ORDER BY order_id DESC LIMIT 1",
            (user_id,)
        )
        if not row: return None
        row['items'] = json.loads(row['items_json'])
        return row

    def get_latest_any_order(self, user_id):
        """Returns the most recent order regardless of status — used for cancel by voice."""
        row = fetchone(
            "SELECT * FROM orders WHERE user_id=? AND status NOT IN ('Cancelled','Delivered') ORDER BY order_id DESC LIMIT 1",
            (user_id,)
        )
        if not row: return None
        row['items'] = json.loads(row['items_json'])
        return row

    def get_all_orders(self, user_id=None):
        return self.get_user_orders(user_id) if user_id else fetchall("SELECT * FROM orders ORDER BY order_id DESC")

    def cancel_order(self, order_id, user_id):
        order = self.get_order(order_id, user_id)
        if not order:
            return {'success': False, 'message': 'Order not found.'}
        if order['status'] == 'Delivered':
            return {'success': False, 'message': 'Order already delivered — cannot cancel.'}
        if order['status'] == 'Cancelled':
            return {'success': False, 'message': 'Order is already cancelled.'}
        if order['status'] == 'Out for Delivery':
            return {'success': False, 'message': "Order is out for delivery — it's too late to cancel. Sorry! 🛵"}
        # Cancellable: Pending, Confirmed, Preparing
        execute(
            "UPDATE orders SET status='Cancelled', payment_status='refunded' WHERE order_id=?",
            (order_id,)
        )
        return {
            'success': True,
            'message': f"Order #{order_id} cancelled ✅ Refund of ₹{order['total_amount']} initiated.",
            'refund':  order['total_amount']
        }

    def modify_order(self, order_id, user_id, quantity):
        order = self.get_order(order_id, user_id)
        if not order or order['status'] not in ('Pending', 'Confirmed'):
            return False
        items = order['items']
        if items: items[0]['quantity'] = quantity
        execute('UPDATE orders SET items_json=? WHERE order_id=?', (json.dumps(items), order_id))
        return True

    def auto_progress(self):
        """
        Advance each order exactly ONE stage if it has been in its current
        stage for at least STAGE_DURATION[status] seconds.
        This prevents orders from jumping multiple stages in one call.
        """
        conn = get_connection()
        c    = conn.cursor()

        for status, duration in STAGE_DURATION.items():
            idx      = STATUS_FLOW.index(status)
            next_s   = STATUS_FLOW[idx + 1]
            # Only advance if the order has been in this status for >= duration seconds
            c.execute(
                """UPDATE orders
                   SET status = ?,
                       status_updated_at = CURRENT_TIMESTAMP
                   WHERE status = ?
                   AND CAST((julianday('now') - julianday(status_updated_at)) * 86400 AS INTEGER) >= ?""",
                (next_s, status, duration)
            )

        conn.commit()
        conn.close()

    def get_history(self, user_id):
        return fetchall(
            'SELECT item_name, SUM(quantity) as total FROM order_history WHERE user_id=? GROUP BY item_name ORDER BY total DESC',
            (user_id,)
        )

    def get_most_ordered(self, user_id):
        row = fetchone(
            'SELECT item_name FROM order_history WHERE user_id=? GROUP BY item_name ORDER BY SUM(quantity) DESC LIMIT 1',
            (user_id,)
        )
        return row['item_name'] if row else None
