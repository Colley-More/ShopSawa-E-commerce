import os

from django.core.management.base import BaseCommand
from products.models import Product


class Command(BaseCommand):
    help = 'Create realistic storefront products for Home, Tech, and Lifestyle categories.'

    def handle(self, *args, **options):
        sample = [
            {
                'name': 'Wireless Headphones',
                'description': 'Noise-cancelling wireless headphones for music, calls, and travel.',
                'price': '500.00',
                'category': 'tech',
                'image_name': 'wireless-headphones.jpg',
            },
            {
                'name': 'Gaming Laptop 15',
                'description': 'High-performance gaming laptop with a fast refresh display and GTX graphics.',
                'price': '20000.00',
                'category': 'tech',
                'image_name': 'gaming-laptop.jpg',
            },
            {
                'name': 'Business Laptop 14',
                'description': 'Lightweight work laptop with long battery life and solid performance.',
                'price': '35000.00',
                'category': 'tech',
                'image_name': 'business-laptop.jpg',
            },
            {
                'name': 'Samsung Galaxy A54',
                'description': '5G smartphone with a sharp display, camera setup, and long battery life.',
                'price': '15000.00',
                'category': 'tech',
                'image_name': 'iphone.jpg',
            },
            {
                'name': 'Apple iPhone 15',
                'description': 'Flagship mobile phone with premium camera quality and smooth performance.',
                'price': '20000.00',
                'category': 'tech',
                'image_name': 'iphone.jpg',
            },
            {
                'name': 'Smartwatch Pro',
                'description': 'Fitness and productivity watch with heart-rate tracking and notifications.',
                'price': '500.00',
                'category': 'tech',
                'image_name': 'smartwatch.jpg',
            },
            {
                'name': 'Electric Kettle',
                'description': 'Fast-heating electric kettle for coffee, tea, and quick hot drinks.',
                'price': '55.00',
                'category': 'home',
                'image_name': 'electric-kettle.jpg',
                'image_url': '/images/electric-kettle.jpg',
            },
            {
                'name': 'Cookware Set',
                'description': 'Durable non-stick cookware set for daily home cooking and meal prep.',
                'price': '120.00',
                'category': 'home',
                'image_name': 'cookware-set.jpg',
                'image_url': '/images/cookware-set.jpg',
            },
            {
                'name': 'Air Fryer',
                'description': 'Healthy cooking appliance for crispy meals with less oil.',
                'price': '140.00',
                'category': 'home',
                'image_name': 'air-fryer.jpg',
                'image_url': '/images/air-fryer.jpg',
            },
            {
                'name': 'Standing Fan',
                'description': 'Powerful air circulator for bedrooms, living rooms, and small offices.',
                'price': '75.00',
                'category': 'home',
                'image_name': 'standing-fan.jpg',
                'image_url': '/images/standing-fan.jpg',
            },
            {
                'name': 'Home Organizer',
                'description': 'Storage organizer that keeps everyday household items neat and accessible.',
                'price': '32.00',
                'category': 'home',
                'image_name': 'home-organizer.svg',
                'image_url': '/images/home-organizer.svg',
                'image_url': '/images/home-organizer.jpg',
            },
            {
                'name': 'Minimal Desk Lamp',
                'description': 'Modern desk lamp with warm lighting for focused work and reading.',
                'price': '28.00',
                'category': 'home',
                'image_name': 'desk-lamp.jpg',
                'image_url': '/images/desk-lamp.jpg',
            },
            {
                'name': 'Running Shoes',
                'description': 'Lightweight everyday trainers built for comfort and all-day movement.',
                'price': '3500.00',
                'category': 'lifestyle',
                'image_name': 'running-shoes.jpg',
            },
            {
                'name': 'Travel Backpack',
                'description': 'Water-resistant backpack with padded compartments and travel-friendly design.',
                'price': '5000.00',
                'category': 'lifestyle',
                'image_name': 'travel-backpack.jpg',
            },
            {
                'name': 'Leather Tote Bag',
                'description': 'Elegant tote for commuting, work, and weekend errands.',
                'price': '3500.00',
                'category': 'lifestyle',
                'image_name': 'tote-bag.jpg',
            },
            {
                'name': 'Fitness Watch',
                'description': 'Track workouts, sleep, heart rate, and daily activity in real time.',
                'price': '500.00',
                'category': 'lifestyle',
                'image_name': 'fitness-watch.jpg',
            },
            
            {
                'name': 'Premium Perfume',
                'description': 'Elegant fragrance for daily wear, gifting, and personal styling.',
                'price': '100.00',
                'category': 'lifestyle',
                'image_name': 'perfume.jpg',
            },
        ]

        for item in sample:
            image = '' if os.environ.get('VERCEL') == '1' else item['image_name']
            image_url = (
                f"/static/images/{item['image_name']}"
                if os.environ.get('VERCEL') == '1'
                else item.get('image_url', '')
            )
            p, created = Product.objects.get_or_create(
                name=item['name'],
                defaults={
                    'description': item['description'],
                    'price': item['price'],
                    'category': item['category'],
                    'image': image,
                    'image_url': image_url,
                },
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f"Created product: {p.name}"))
            else:
                needs_update = (
                    p.description != item['description']
                    or str(p.price) != str(item['price'])
                    or p.category != item['category']
                    or (p.image.name if p.image else '') != image
                    or p.image_url != image_url
                )
                if needs_update:
                    p.description = item['description']
                    p.price = item['price']
                    p.category = item['category']
                    p.image = image
                    p.image_url = image_url
                    p.save(update_fields=['description', 'price', 'category', 'image', 'image_url'])
                    self.stdout.write(self.style.SUCCESS(f"Updated product: {p.name}"))
                else:
                    self.stdout.write(self.style.NOTICE(f"Product already exists: {p.name}"))
