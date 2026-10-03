from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from products.models import Product


class CartTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='shopper', password='password123')
        self.client.login(username='shopper', password='password123')
        self.p = Product.objects.create(name='Cart Item', description='x', price='5.00')

    def test_add_to_cart_session(self):
        resp = self.client.post(reverse('cart:add', args=[self.p.id]))
        # Should redirect to cart view
        self.assertEqual(resp.status_code, 302)
        session = self.client.session
        cart = session.get('cart')
        self.assertIsNotNone(cart)
        self.assertEqual(cart.get(str(self.p.id)), 1)

    def test_add_htmx_updates_mini_cart(self):
        resp = self.client.post(reverse('cart:add_htmx', args=[self.p.id]), HTTP_HX_REQUEST='true')
        self.assertEqual(resp.status_code, 200)
        self.assertIn('items', resp.content.decode())

