from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.reverse import reverse


@api_view(['GET'])
@permission_classes([AllowAny])
def api_home(request):
    """Entry point of the Jewellery Shop API. Lists the main endpoints."""
    return Response({
        'name': 'Jewellery Shop API',
        'version': '1.0.0',
        'endpoints': {
            'register': reverse('register', request=request),
            'login': reverse('login', request=request),
            'token_refresh': reverse('token-refresh', request=request),
            'me': reverse('me', request=request),
            'categories': reverse('category-list', request=request),
            'products': reverse('product-list', request=request),
            'orders': reverse('order-list', request=request),
            'admin_panel': reverse('admin:index', request=request),
        },
        'docs': 'See README.md for setup instructions and the full API reference.',
    })