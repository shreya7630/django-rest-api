# Jewellery Shop Inventory & Orders API

A REST API for a small jewellery shop, built with Django REST Framework and MySQL. Customers register, browse products and place orders. Admins manage the catalogue and move orders through their lifecycle.

## Features

- JWT authentication: register, login, token refresh, and a protected `/me` endpoint
- Role-based access: anyone can browse, only admins can change the catalogue
- Product and category CRUD with search, filtering, sorting and pagination
- Order placement that checks stock, calculates the total and reduces stock inside one database transaction
- Order cancellation that restores stock, and an admin-controlled status workflow
- 27 automated tests

## Tech stack

Python 3.12, Django 5.2 (LTS), Django REST Framework, SimpleJWT, MySQL 8.0

## Database design

![Database schema](docs/er-diagram.png)

- A category has many products; a user has many orders; an order has many order items; each order item points to one product.
- `price_at_purchase` on each order item stores the price the customer actually paid, so later price changes don't alter old orders.
- Products that appear in orders can't be deleted (`PROTECT`). They are hidden with `is_active = false` instead.

## Project structure

```
jewellery-shop-api/
├── accounts/          # registration, login, /me
├── config/            # settings and root URLs
├── shop/
│   ├── models.py      # Category, Product, Order, OrderItem
│   ├── serializers.py
│   ├── permissions.py # IsAdminOrReadOnly
│   ├── services.py    # order placement, cancellation, status rules
│   ├── views.py
│   ├── urls.py
│   └── tests.py
├── docs/er-diagram.png
├── .env.example
├── requirements.txt
└── manage.py
```

## Getting started

Requirements: Python 3.12+, MySQL 8.0+, Git.

```bash
git clone https://github.com/shreya7630/jewellery-shop-api.git
cd YOUR-REPO
python -m venv venv
venv\Scripts\activate          # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
```

Create the database in MySQL:

```sql
CREATE DATABASE project_db CHARACTER SET utf8mb4;
```

Copy the env template and fill in your values (MySQL password and a secret key):

```bash
copy .env.example .env         # Mac/Linux: cp .env.example .env
```

Create the tables, an admin account, and start the server:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

The API is now at `http://127.0.0.1:8000/api/`. The admin panel is at `/admin/`.

## Quick tour

1. Start the server and open `http://127.0.0.1:8000/` for a list of all endpoints.
2. Load the demo catalogue: `python manage.py loaddata sample_data`
3. Create an admin account with `python manage.py createsuperuser`, then log in at `/admin/` to add or edit products.
4. Register at `/api/auth/register/` and log in at `/api/auth/login/`. Send the access token as `Authorization: Bearer <token>` to place orders at `/api/orders/`.

Browsing `/api/products/` in a browser works without logging in. For POST, PATCH and DELETE requests, use curl or a tool like Thunder Client, because the browser can't send the token header.

## Running the tests

```bash
python manage.py test
```

Django creates a temporary test database, so your real data is not touched.

## API reference

| Method | Endpoint | Access | Description |
|---|---|---|---|
| POST | `/api/auth/register/` | Public | Create an account |
| POST | `/api/auth/login/` | Public | Get access and refresh tokens |
| POST | `/api/auth/token/refresh/` | Public | Get a new access token |
| GET | `/api/auth/me/` | Logged in | Current user details |
| GET | `/api/categories/` | Public | List categories |
| POST, PUT, PATCH, DELETE | `/api/categories/` and `/api/categories/{id}/` | Admin | Manage categories |
| GET | `/api/products/` | Public | List active products |
| GET | `/api/products/{id}/` | Public | Product details |
| POST, PUT, PATCH, DELETE | `/api/products/` and `/api/products/{id}/` | Admin | Manage products |
| POST | `/api/orders/` | Logged in | Place an order |
| GET | `/api/orders/` | Logged in | Own orders (admins see all) |
| GET | `/api/orders/{id}/` | Logged in | Order details |
| POST | `/api/orders/{id}/cancel/` | Owner (pending only) or admin | Cancel an order and restore stock |
| PATCH | `/api/orders/{id}/status/` | Admin | Change order status |

Product list query parameters: `search`, `category`, `min_price`, `max_price`, `in_stock=true`, `ordering` (for example `-price`), `page`.

Order status rules:
____________________________________
|    From   |  Allowed next status |
|-----------|----------------------|
|  pending  | confirmed, cancelled |
| confirmed |  shipped, cancelled  |
|  shipped  |         none         |
| cancelled |         none         |
------------------------------------

Send the access token in the header: `Authorization: Bearer <access_token>`

## Example requests

Register:

```bash
curl -X POST http://127.0.0.1:8000/api/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{"username": "asha", "email": "asha@example.com", "password": "Str0ng!Pass99"}'
```

Log in (returns `access` and `refresh` tokens):

```bash
curl -X POST http://127.0.0.1:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"username": "asha", "password": "Str0ng!Pass99"}'
```

Place an order:

```bash
curl -X POST http://127.0.0.1:8000/api/orders/ \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"items": [{"product": 1, "quantity": 2}]}'
```

Example response:

```json
{
  "id": 1,
  "status": "pending",
  "total_amount": "998.00",
  "created_at": "2026-11-29T10:30:00Z",
  "items": [
    {
      "id": 1,
      "product": 1,
      "product_name": "Silver Hoop Earrings",
      "quantity": 2,
      "price_at_purchase": "499.00"
    }
  ]
}
```

## Design decisions

- Order placement lives in `shop/services.py`, not in the view, so the business rules sit in one testable place.
- Placing or cancelling an order runs in a database transaction, and product rows are locked with `select_for_update`, so two customers cannot buy the last item at the same time.
- Customers can only query their own orders. Another user's order returns 404.
- The ORM uses parameterised queries, which protects against SQL injection.

## Future improvements

- Docker setup and deployment
- Logout with refresh token blacklisting
- Rate limiting
- Interactive API docs with Swagger/OpenAPI
- Product images and email notifications for orders
- GitHub Actions to run the tests on every push
- Adding Email Verifications