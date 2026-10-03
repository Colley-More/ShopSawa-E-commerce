import os
import sys
import django
from datetime import datetime
from pathlib import Path

# Ensure project root is on sys.path so `ecommerce` package imports work
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ecommerce.settings')
django.setup()

from products.models import Product
from orders.models import Order
from payments import daraja as daraja_mod
from payments.tasks import verify_payment

# Ensure a product exists
p, _ = Product.objects.get_or_create(name='Verify Test Product', defaults={'description': 'x', 'price': '1.00'})

# Create an order with a fake CheckoutRequestID
order = Order.objects.create(phone_number='254700000000', total=1.0, mpesa_checkout_id='CR999')
print('Created order id:', order.id)

# Monkeypatch Daraja.Daraja to return a successful query response
class DummyDaraja:
    def __init__(self, *a, **k):
        pass

    def query_stk(self, checkout_id):
        return {
            'Body': {
                'stkCallback': {
                    'ResultCode': 0,
                    'ResultDesc': 'Success',
                    'CallbackMetadata': {
                        'Item': [
                            {'Name': 'MpesaReceiptNumber', 'Value': 'ABC-VERIFY-123'},
                            {'Name': 'Amount', 'Value': 1},
                            {'Name': 'TransactionDate', 'Value': int(datetime.utcnow().strftime('%Y%m%d%H%M%S'))},
                        ]
                    }
                }
            }
        }

# Apply monkeypatch
daraja_mod.Daraja = lambda *a, **k: DummyDaraja()

# Run the Celery task synchronously via .apply
result = verify_payment.apply(args=(order.id,))
print('Task result:', result.get())

# Refresh order and print status
order.refresh_from_db()
print('Order status:', order.status)
print('Order mpesa_receipt:', order.mpesa_receipt)
print('Order mpesa_amount:', order.mpesa_amount)
print('Order mpesa_transaction_date:', order.mpesa_transaction_date)
