from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Landing / Public
    path('', views.landing_view, name='landing'),
    
    # Auth
    path('home/', views.home_view, name='home'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Student
    path('student/', views.student_home, name='student_home'),
    path('order/<int:location_id>/', views.order_place, name='order_place'),
    path('orders/', views.my_orders, name='my_orders'),
    path('profile/', views.student_profile, name='student_profile'),

    # Admin
    path('admin-panel/', views.admin_home, name='admin_home'),
    path('admin-panel/orders/', views.admin_orders, name='admin_orders'),
    path('admin-panel/orders/<int:order_id>/approve/', views.approve_order, name='approve_order'),
    path('admin-panel/orders/<int:order_id>/complete/', views.complete_order, name='complete_order'),
    path('admin-panel/stock/', views.admin_stock, name='admin_stock'),
    path('admin-panel/profile/', views.admin_profile, name='admin_profile'),

    # API / AJAX
    path('api/location/<int:location_id>/stock/', views.api_location_stock, name='api_location_stock'),
    path('api/my-order/', views.api_my_active_order, name='api_my_active_order'),
]
