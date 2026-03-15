"""billing.py — Bill summary generator."""
import json
from modules.database import fetchone

TAX_RATE      = 0.05   # 5%
DELIVERY_FEE  = 30

class BillingEngine:
    def generate(self, order):
        items      = order.get('items', [])
        if isinstance(items, str):
            items = json.loads(items)

        line_items = []
        subtotal   = 0

        for item in items:
            row   = fetchone('SELECT price FROM menu WHERE item_name=?', (item['item_name'],))
            price = row['price'] if row else 0
            qty   = item.get('quantity', 1)

            extra_cost = 0
            customs    = item.get('customizations', [])
            import re
            for c in customs:
                m = re.search(r'\+₹(\d+)', c)
                if m: extra_cost += int(m.group(1))

            unit_total = (price + extra_cost) * qty
            subtotal  += unit_total

            line_items.append({
                'item_name':      item['item_name'],
                'quantity':       qty,
                'unit_price':     price,
                'customizations': customs,
                'extra_cost':     extra_cost,
                'total':          unit_total,
            })

        tax          = round(subtotal * TAX_RATE)
        total        = subtotal + tax + DELIVERY_FEE

        return {
            'order_id':     order.get('order_id'),
            'line_items':   line_items,
            'subtotal':     subtotal,
            'tax':          tax,
            'delivery_fee': DELIVERY_FEE,
            'total':        total,
            'payment_method': order.get('payment_method', 'cash'),
        }
