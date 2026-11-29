from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Category, Order, Product

User = get_user_model()

PASSWORD = 'Str0ng!Pass99'


class ShopTestBase(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            'admin', 'admin@example.com', PASSWORD, is_staff=True
        )
        self.customer = User.objects.create_user('asha', 'asha@example.com', PASSWORD)
        self.category = Category.objects.create(name='Earrings')
        self.hoops = Product.objects.create(
            category=self.category, name='Silver Hoops',
            price=Decimal('500.00'), stock=5,
        )
        self.studs = Product.objects.create(
            category=self.category, name='Pearl Studs',
            price=Decimal('300.00'), stock=2,
        )


class ProductTests(ShopTestBase):
    def new_product_data(self):
        return {
            'category': self.category.id,
            'name': 'Gold Charm',
            'price': '250.00',
            'stock': 10,
        }

    def test_anyone_can_list_products(self):
        response = self.client.get('/api/products/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 2)

    def test_anonymous_cannot_create_product(self):
        response = self.client.post('/api/products/', self.new_product_data(), format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_customer_cannot_create_product(self):
        self.client.force_authenticate(self.customer)
        response = self.client.post('/api/products/', self.new_product_data(), format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_create_product(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post('/api/products/', self.new_product_data(), format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Product.objects.count(), 3)

    def test_negative_price_is_rejected(self):
        self.client.force_authenticate(self.admin)
        data = self.new_product_data()
        data['price'] = '-5'
        response = self.client.post('/api/products/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_inactive_products_are_hidden_from_customers(self):
        self.studs.is_active = False
        self.studs.save()
        response = self.client.get('/api/products/')
        self.assertEqual(response.data['count'], 1)

    def test_price_filter_returns_only_matching_products(self):
        response = self.client.get('/api/products/?min_price=400')
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['name'], 'Silver Hoops')

    def test_invalid_price_filter_returns_400(self):
        response = self.client.get('/api/products/?min_price=abc')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cannot_delete_category_that_has_products(self):
        self.client.force_authenticate(self.admin)
        response = self.client.delete(f'/api/categories/{self.category.id}/')
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)


class OrderTests(ShopTestBase):
    def setUp(self):
        super().setUp()
        self.client.force_authenticate(self.customer)

    def place(self, items):
        return self.client.post('/api/orders/', {'items': items}, format='json')

    def place_simple_order(self, quantity=2):
        self.place([{'product': self.hoops.id, 'quantity': quantity}])
        return Order.objects.get()

    def test_order_calculates_total_and_reduces_stock(self):
        response = self.place([
            {'product': self.hoops.id, 'quantity': 2},
            {'product': self.studs.id, 'quantity': 1},
        ])
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Decimal(response.data['total_amount']), Decimal('1300.00'))
        self.hoops.refresh_from_db()
        self.studs.refresh_from_db()
        self.assertEqual(self.hoops.stock, 3)
        self.assertEqual(self.studs.stock, 1)

    def test_not_enough_stock_rolls_everything_back(self):
        response = self.place([
            {'product': self.hoops.id, 'quantity': 1},
            {'product': self.studs.id, 'quantity': 99},
        ])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.hoops.refresh_from_db()
        self.assertEqual(self.hoops.stock, 5)
        self.assertEqual(Order.objects.count(), 0)

    def test_empty_order_is_rejected(self):
        response = self.place([])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_zero_quantity_is_rejected(self):
        response = self.place([{'product': self.hoops.id, 'quantity': 0}])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_price_is_frozen_at_purchase_time(self):
        order = self.place_simple_order(quantity=1)
        self.hoops.price = Decimal('900.00')
        self.hoops.save()
        self.assertEqual(order.items.get().price_at_purchase, Decimal('500.00'))

    def test_user_cannot_see_another_users_order(self):
        order = self.place_simple_order()
        other = User.objects.create_user('ben', 'ben@example.com', PASSWORD)
        self.client.force_authenticate(other)
        response = self.client.get(f'/api/orders/{order.id}/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_cancelling_a_pending_order_restores_stock(self):
        order = self.place_simple_order(quantity=2)
        response = self.client.post(f'/api/orders/{order.id}/cancel/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.hoops.refresh_from_db()
        order.refresh_from_db()
        self.assertEqual(self.hoops.stock, 5)
        self.assertEqual(order.status, 'cancelled')

    def test_customer_cannot_cancel_a_confirmed_order(self):
        order = self.place_simple_order()
        order.status = 'confirmed'
        order.save()
        response = self.client.post(f'/api/orders/{order.id}/cancel/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_only_admin_can_update_order_status(self):
        order = self.place_simple_order()
        url = f'/api/orders/{order.id}/status/'

        response = self.client.patch(url, {'status': 'confirmed'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(self.admin)
        response = self.client.patch(url, {'status': 'confirmed'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_invalid_status_jump_is_rejected(self):
        order = self.place_simple_order()
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            f'/api/orders/{order.id}/status/', {'status': 'shipped'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)