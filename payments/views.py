from django.shortcuts import render, redirect
from django.urls import reverse
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse, HttpResponse
import json
import os
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required

from products.models import Product
from orders.models import Order, OrderItem
from . import daraja as daraja_mod


@login_required(login_url='login')
def checkout(request):
    cart = request.session.get('cart', {})
    if not cart:
        return redirect(reverse('products:list'))

    product_ids = [int(pid) for pid in cart.keys()]
    products = Product.objects.filter(id__in=product_ids)
    total = 0
    for p in products:
        total += float(p.price) * cart.get(str(p.id), 0)

    if request.method == 'POST':
        phone = request.POST.get('phone')
        if not phone:
            return render(request, 'payments/checkout.html', {'total': total, 'error': 'Please enter your M-PESA phone number.'})

        formatted_phone = daraja_mod.format_phone_number(phone)
        order = Order.objects.create(phone_number=formatted_phone, total=total)
        for p in products:
            qty = cart.get(str(p.id), 0)
            if qty:
                OrderItem.objects.create(order=order, product=p, quantity=qty, price=p.price)

        callback_url = os.environ.get('MPESA_CALLBACK_URL') or request.build_absolute_uri(reverse('payments:callback'))
        daraja = daraja_mod.Daraja(callback_url=callback_url)
        try:
            resp = daraja.stk_push(phone_number=formatted_phone, amount=int(total) if total >= 1 else 1, account_reference=str(order.id))
            order.mpesa_checkout_id = resp.get('CheckoutRequestID') or resp.get('MerchantRequestID')
            order.save()
            request.session['cart'] = {}
            return render(request, 'payments/checkout_success.html', {'order': order, 'response': resp})
        except Exception as e:
            order.status = 'failed'
            order.save()
            return render(request, 'payments/checkout_error.html', {'error': str(e)})

    return render(request, 'payments/checkout.html', {'total': total})


@csrf_exempt
def daraja_callback(request):
    """Handle Daraja (M-PESA) payment callbacks (STK push results).

    Expects a JSON body from Safaricom with structure containing `stkCallback`.
    Updates the corresponding Order `status` based on `ResultCode`.
    """
    if request.method != 'POST':
        return HttpResponse(status=405)

    try:
        payload = json.loads(request.body.decode('utf-8'))
    except Exception:
        return HttpResponse(status=400)

    # Navigate to stkCallback if present
    body = payload.get('Body') or {}
    stk = body.get('stkCallback') if isinstance(body, dict) else None
    if not stk:
        return HttpResponse(status=200)

    checkout_id = stk.get('CheckoutRequestID') or stk.get('MerchantRequestID')
    result_code = stk.get('ResultCode')
    result_desc = stk.get('ResultDesc')

    # Try to find order by mpesa_checkout_id
    order = None
    if checkout_id:
        try:
            order = Order.objects.filter(mpesa_checkout_id=checkout_id).first()
        except Exception:
            order = None

    if not order:
        # fallback: try to find by account reference in callback metadata items
        callback_meta = stk.get('CallbackMetadata') or {}
        items = callback_meta.get('Item', []) if isinstance(callback_meta, dict) else []
        account_ref = None
        for it in items:
            if it.get('Name') == 'AccountReference':
                account_ref = it.get('Value')
                break
        if account_ref:
            try:
                order = Order.objects.filter(id=account_ref).first()
            except Exception:
                order = None

    if not order:
        return HttpResponse(status=200)

    # Extract CallbackMetadata items (if present) to persist receipt details
    callback_meta = stk.get('CallbackMetadata') or {}
    items = callback_meta.get('Item', []) if isinstance(callback_meta, dict) else []

    # Map item names to values
    meta = {}
    for it in items:
        name = it.get('Name')
        if name:
            meta[name] = it.get('Value')

    if result_code == 0:
        order.status = 'paid'
        # Common item names: MpesaReceiptNumber, Amount, TransactionDate, PhoneNumber
        mpesa_receipt = meta.get('MpesaReceiptNumber') or meta.get('ReceiptNumber')
        amount = meta.get('Amount')
        tx_date = meta.get('TransactionDate')
        if mpesa_receipt:
            order.mpesa_receipt = str(mpesa_receipt)
        if amount:
            try:
                order.mpesa_amount = float(amount)
            except Exception:
                pass
        if tx_date:
            # Daraja returns TransactionDate as integer YYYYMMDDHHMMSS; try to parse safely
            try:
                from datetime import datetime
                from django.utils import timezone
                s = str(tx_date)
                dt = datetime.strptime(s, '%Y%m%d%H%M%S')
                order.mpesa_transaction_date = timezone.make_aware(dt)
            except Exception:
                pass
    else:
        order.status = 'failed'

    order.save()

    return JsonResponse({'ResultCode': 0, 'ResultDesc': 'Accepted'})


@staff_member_required
def query_order(request, order_id):
    """Staff-only view to query Daraja for a specific order and show the raw response."""
    try:
        order = Order.objects.get(id=order_id)
    except Order.DoesNotExist:
        return HttpResponse('Order not found', status=404)

    if not order.mpesa_checkout_id:
        return HttpResponse('Order has no mpesa checkout id set', status=400)

    daraja = daraja_mod.Daraja()
    try:
        resp = daraja.query_stk(order.mpesa_checkout_id)
    except Exception as e:
        return HttpResponse(f'Error querying Daraja: {e}', status=500)

    # Attempt to update order similarly to verify_payment
    body = resp.get('Body') or {}
    stk = body.get('stkCallback') if isinstance(body, dict) else None
    if stk:
        rc = stk.get('ResultCode')
        if rc == 0:
            order.status = 'paid'
        else:
            order.status = 'failed'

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
                s = str(meta.get('TransactionDate'))
                order.mpesa_transaction_date = datetime.strptime(s, '%Y%m%d%H%M%S')
            except Exception:
                pass

        order.save()

    return JsonResponse({'order_id': order.id, 'status': order.status, 'raw': resp})
