from django.urls import path
from . import views

app_name = 'cart'

urlpatterns = [
    path('', views.view_cart, name='view'),
    path('add/<int:product_id>/', views.add_to_cart, name='add'),
    path('buy-now/<int:product_id>/', views.buy_now, name='buy_now'),
    path('add-htmx/<int:product_id>/', views.add_to_cart_htmx, name='add_htmx'),
    path('update-qty/<int:product_id>/', views.update_quantity_htmx, name='update_qty'),
    path('clear/', views.clear_cart, name='clear'),
]
