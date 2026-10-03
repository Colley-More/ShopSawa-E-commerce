from django.test import TestCase
from django.urls import reverse
from .models import Product


class ProductViewsTests(TestCase):
    def setUp(self):
        Product.objects.create(name='Test Product', description='Desc', price='9.99', category='products')
        Product.objects.create(name='Home Product', description='Home item', price='12.50', category='home')

    def test_product_list(self):
        resp = self.client.get(reverse('products:list'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Test Product')

    def test_category_filters(self):
        resp = self.client.get(reverse('products:list') + '?category=home')
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Home Product')
        self.assertNotContains(resp, 'Test Product')
