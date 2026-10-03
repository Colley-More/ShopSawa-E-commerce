from django.db import models
from products.models import Product


class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
    ]
    created_at = models.DateTimeField(auto_now_add=True)
    phone_number = models.CharField(max_length=32)
    total = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    mpesa_checkout_id = models.CharField(max_length=255, blank=True, null=True)
    mpesa_receipt = models.CharField(max_length=255, blank=True, null=True)
    mpesa_amount = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    mpesa_transaction_date = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return f'Order {self.id} - {self.phone_number} - {self.total}'


class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f'{self.quantity} x {self.product.name}'
