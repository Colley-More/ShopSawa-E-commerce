from celery import shared_task
from orders.models import Order
from . import daraja as daraja_mod


@shared_task(bind=True)
def verify_payment(self, order_id):
    """Background task to verify payment status for an order.

    This is a placeholder: replace with a Daraja transaction status query
    if available, or perform further reconciliation logic.
    """
    try:
        order = Order.objects.get(id=order_id)
    except Order.DoesNotExist:
        return {'order': order_id, 'error': 'not found'}

    # If we have a CheckoutRequestID, query Daraja for STK status
    result = {'order': order_id, 'status': order.status}
    if order.mpesa_checkout_id:
        try:
            daraja = daraja_mod.Daraja()
            resp = daraja.query_stk(order.mpesa_checkout_id)
            result['raw'] = resp
            # Try to parse response structure for ResultCode/CallbackMetadata
            body = resp.get('Body') or {}
            stk = body.get('stkCallback') if isinstance(body, dict) else None
            if stk:
                rc = stk.get('ResultCode')
                if rc == 0:
                    order.status = 'paid'
                else:
                    order.status = 'failed'

                # persist metadata if present
                cbmeta = stk.get('CallbackMetadata') or {}
                items = cbmeta.get('Item', []) if isinstance(cbmeta, dict) else []
                meta = {it.get('Name'): it.get('Value') for it in items if it.get('Name')}
                if meta.get('MpesaReceiptNumber'):
                    order.mpesa_receipt = str(meta.get('MpesaReceiptNumber'))
                if meta.get('Amount'):
                    try:
                        order.mpesa_amount = float(meta.get('Amount'))
                    except Exception:
                        pass
                if meta.get('TransactionDate'):
                    try:
                        from datetime import datetime
                        from django.utils import timezone
                        s = str(meta.get('TransactionDate'))
                        dt = datetime.strptime(s, '%Y%m%d%H%M%S')
                        order.mpesa_transaction_date = timezone.make_aware(dt)
                    except Exception:
                        pass

                order.save()
                result['status'] = order.status
        except Exception as e:
            result['error'] = str(e)

    return result
