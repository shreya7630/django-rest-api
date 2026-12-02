from rest_framework import status
from rest_framework.test import APITestCase


class HomeTests(APITestCase):
    def test_home_is_public_and_lists_endpoints(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('products', response.data['endpoints'])