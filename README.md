# SevenBite – Django Web Application

SevenBite is a **sustainable campus dining platform** that allows university students to order **blind boxes** — mystery meal boxes made from surplus cafeteria food to reduce food waste. This is the web (Django) version of the original Android/Kotlin app.

---

## Features

### Student
- Register / Login / Logout
- Browse 4 campus venues (Kırmızı Cafe, Mavi Cafe, Cafeteria, Glass Dome)
- Order up to 2 blind boxes (Small / Medium / Large) per session
- Live stock counter updated via AJAX every 15 seconds
- View active orders and collection code
- View order history
- Sustainability score tracking
- Edit profile (name, email, phone)
- Allergen warning banner

### Admin
- Admin dashboard with stats
- Approve pending student orders
- Mark orders as completed
- Update blind box stock per venue
- Search & filter orders by username, code, or status
- Pagination (10 orders per page)
- Edit admin profile

### Technical
- Django REST-style API endpoints for stock & order status (JSON)
- AJAX live updates on order status page (polls every 10 seconds)
- Authentication & authorization with role-based access (student/admin)
- SQLite database (easy to swap to PostgreSQL for deployment)
- Bootstrap 5 responsive UI

---

## Setup Instructions (Anaconda Prompt)

### 1. Create Conda Environment
```bash
conda create -n sevenbite python=3.11
conda activate sevenbite
```

### 2. Install Django
```bash
pip install django
```

### 3. Navigate to Project
```bash
cd path\to\sevenbite
```

### 4. Run Migrations
```bash
python manage.py makemigrations canteen
python manage.py migrate
```

### 5. Seed Initial Data
```bash
python manage.py seed
```
This creates:
- 4 campus locations with stock
- Admin user: `admin` / `admin123`
- Demo student: `student` / `student123`

### 6. Run Tests
```bash
python manage.py test canteen
```

### 7. Start Server
```bash
python manage.py runserver
```

Open: **http://127.0.0.1:8000**

---

## Project Structure

```
sevenbite/
├── manage.py
├── sevenbite/          # Django project config
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── canteen/            # Main app
│   ├── models.py       # UserProfile, Location, Order
│   ├── views.py        # All views (student + admin + API)
│   ├── forms.py        # Registration, Order, Stock forms
│   ├── urls.py         # URL routing
│   ├── admin.py        # Django admin config
│   ├── tests.py        # Unit + integration tests
│   └── management/
│       └── commands/
│           └── seed.py # Initial data seeder
├── templates/
│   ├── base.html
│   ├── registration/
│   │   ├── login.html
│   │   └── register.html
│   └── canteen/
│       ├── student_home.html
│       ├── order_place.html
│       ├── my_orders.html
│       ├── student_profile.html
│       ├── admin_home.html
│       ├── admin_orders.html
│       ├── admin_stock.html
│       └── admin_profile.html
└── static/
```

---

## Models

### UserProfile
Extends Django's built-in `User` model.
- `role`: `student` or `admin`
- `sustainability_score`: Points earned by ordering blind boxes
- `phone_number`: Optional contact info

### Location
Represents a campus cafe/venue.
- `name`: Display name (e.g. "Kırmızı Cafe")
- `location_id`: Unique code matching the Kotlin app
- `small_box_stock`, `medium_box_stock`, `large_box_stock`: Current inventory

### Order
A blind box order.
- `user`: ForeignKey to User
- `location`: ForeignKey to Location
- `small/medium/large_box_qty`: Number of each box type ordered
- `status`: `pending` → `active` → `completed`
- `collection_code`: Auto-generated 6-character code for pickup
- `sustainability_score_impact`: Points added per order (boxes × 10)

---

## API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/api/location/<id>/stock/` | GET | Returns JSON stock for a location |
| `/api/my-order/` | GET | Returns the user's current active/pending order |

---

## Deployment (PythonAnywhere)

1. Upload project to PythonAnywhere
2. Create a virtual environment and install `django`
3. Set `DEBUG = False` and add your domain to `ALLOWED_HOSTS`
4. Run `python manage.py collectstatic`
5. Configure the WSGI file to point to `sevenbite.wsgi`
6. Run migrations and seed command on PythonAnywhere console
