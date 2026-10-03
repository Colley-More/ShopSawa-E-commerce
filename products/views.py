from django.shortcuts import render
from .models import Product


def product_list(request):
    selected = request.GET.get('category', 'products')
    valid_categories = ['products', 'home', 'tech', 'lifestyle']
    if selected not in valid_categories:
        selected = 'products'

    if selected == 'products':
        products = Product.objects.all()[:12]
    else:
        products = Product.objects.filter(category=selected)[:12]

    return render(request, 'products/list.html', {
        'products': products,
        'selected_category': selected,
        'categories': valid_categories,
    })
