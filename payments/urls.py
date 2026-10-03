from django.urls import path
from .views import checkout, daraja_callback, query_order

app_name = 'payments'

urlpatterns = [
    path('checkout/', checkout, name='checkout'),
    path('callback/', daraja_callback, name='callback'),
    path('query/<int:order_id>/', query_order, name='query'),
]
