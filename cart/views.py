from django.contrib.auth.decorators import login_required
from urllib.parse import urlencode
from django.shortcuts import redirect, render, get_object_or_404
from django.urls import reverse
from products.models import Product


@login_required(login_url='login')
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    cart = request.session.get('cart', {})
    cart[str(product_id)] = cart.get(str(product_id), 0) + 1
    request.session['cart'] = cart
    return redirect(reverse('cart:view'))


@login_required(login_url='login')
def buy_now(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    cart = request.session.get('cart', {})
    cart[str(product_id)] = 1
    request.session['cart'] = cart
    return redirect(reverse('payments:checkout'))


def view_cart(request):
    cart = request.session.get('cart', {})
    product_ids = [int(pid) for pid in cart.keys()]
    products = Product.objects.filter(id__in=product_ids)
    items = []
    total = 0
    for p in products:
        qty = cart.get(str(p.id), 0)
        subtotal = p.price * qty
        items.append({'product': p, 'quantity': qty, 'subtotal': subtotal})
        total += subtotal
    return render(request, 'cart/cart.html', {'items': items, 'total': total})


def clear_cart(request):
    request.session['cart'] = {}
    return redirect(reverse('products:list'))


@login_required(login_url='login')
def add_to_cart_htmx(request, product_id):
    """Add an item to the session cart and return the mini-cart fragment for HTMX swaps."""
    product = get_object_or_404(Product, pk=product_id)
    cart = request.session.get('cart', {})
    cart[str(product_id)] = cart.get(str(product_id), 0) + 1
    request.session['cart'] = cart

    # compute summary for mini-cart
    total_items = sum(cart.values())
    # compute total price
    product_ids = [int(pid) for pid in cart.keys()]
    products = Product.objects.filter(id__in=product_ids)
    total = 0
    for p in products:
        total += float(p.price) * cart.get(str(p.id), 0)

    return render(request, 'cart/mini_cart.html', {'total_items': total_items, 'total': total})


def update_quantity_htmx(request, product_id):
    """Update quantity for a product in cart via HTMX.

    Expects `action` POST param: 'inc', 'dec', or 'set' (with `qty`). Returns updated cart fragment.
    """
    cart = request.session.get('cart', {})
    pid = str(product_id)
    action = request.POST.get('action')
    if action == 'inc':
        cart[pid] = cart.get(pid, 0) + 1
    elif action == 'dec':
        if cart.get(pid, 0) > 1:
            cart[pid] = cart.get(pid, 0) - 1
        else:
            cart.pop(pid, None)
    elif action == 'set':
        try:
            qty = int(request.POST.get('qty', 0))
            if qty > 0:
                cart[pid] = qty
            else:
                cart.pop(pid, None)
        except Exception:
            pass

    request.session['cart'] = cart

    # Recompute cart context
    product_ids = [int(pid) for pid in cart.keys()]
    products = Product.objects.filter(id__in=product_ids)
    items = []
    total = 0
    for p in products:
        qty = cart.get(str(p.id), 0)
        subtotal = p.price * qty
        items.append({'product': p, 'quantity': qty, 'subtotal': subtotal})
        total += subtotal

    return render(request, 'cart/cart_items.html', {'items': items, 'total': total})
