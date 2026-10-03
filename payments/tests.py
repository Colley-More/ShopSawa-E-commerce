import json
import os
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from products.models import Product
from orders.models import Order


class PaymentsTests(TestCase):
    def setUp(self):
        self.p = Product.objects.create(name='Phone', description='x', price='80.00', category='tech')
        self.user = get_user_model().objects.create_user(username='buyer', email='buyer@example.com', password='secret123')

    def test_checkout_requires_login(self):
        session = self.client.session
        session['cart'] = {str(self.p.id): 1}
        session.save()

        resp = self.client.get(reverse('payments:checkout'))
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/accounts/login/', resp.url)

    def test_checkout_creates_order_and_calls_daraja(self):
        self.client.login(username='buyer', password='secret123')
        session = self.client.session
        session['cart'] = {str(self.p.id): 1}
        session.save()

        from payments import daraja as daraja_mod

        class Dummy:
            def stk_push(self, phone_number, amount, account_reference, transaction_desc=''):
                return {'CheckoutRequestID': 'CR123', 'ResponseCode': '0'}

        self._orig = daraja_mod.Daraja
        daraja_mod.Daraja = lambda *a, **k: Dummy()

        resp = self.client.post(reverse('payments:checkout'), {'phone': '0700000000'})
        self.assertEqual(resp.status_code, 200)
        order = Order.objects.first()
        self.assertIsNotNone(order)
        self.assertEqual(order.mpesa_checkout_id, 'CR123')

        daraja_mod.Daraja = self._orig

    def test_checkout_uses_live_callback_url_for_daraja(self):
        self.client.login(username='buyer', password='secret123')
        session = self.client.session
        session['cart'] = {str(self.p.id): 1}
        session.save()

        from unittest.mock import patch
        from payments import daraja as daraja_mod

        class Dummy:
            def stk_push(self, phone_number, amount, account_reference, transaction_desc=''):
                return {'CheckoutRequestID': 'CR123', 'ResponseCode': '0'}

        with patch.dict(os.environ, {'MPESA_CALLBACK_URL': 'https://example.ngrok-free.app/payments/callback/'}, clear=False):
            with patch.object(daraja_mod, 'Daraja', return_value=Dummy()) as mock_daraja:
                resp = self.client.post(reverse('payments:checkout'), {'phone': '0700000000'})
                self.assertEqual(resp.status_code, 200)
                self.assertEqual('https://example.ngrok-free.app/payments/callback/', mock_daraja.call_args.kwargs['callback_url'])

    def test_daraja_callback_updates_order(self):
        order = Order.objects.create(phone_number='254700000000', total=80.0, mpesa_checkout_id='CR123')

        payload = {
            'Body': {
                'stkCallback': {
                    'CheckoutRequestID': 'CR123',
                    'ResultCode': 0,
                    'ResultDesc': 'Success',
                    'CallbackMetadata': {
                        'Item': [
                            {'Name': 'MpesaReceiptNumber', 'Value': 'ABC123'},
                            {'Name': 'Amount', 'Value': 80},
                            {'Name': 'TransactionDate', 'Value': 20260929083000},
                        ]
                    }
                }
            }
        }

        resp = self.client.post(reverse('payments:callback'), data=json.dumps(payload), content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.status, 'paid')
        self.assertEqual(order.mpesa_receipt, 'ABC123')
