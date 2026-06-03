from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.db.models import Q
from .models import UserProfile, Location, Order
from .forms import RegistrationForm, UserProfileForm, OrderForm, LocationStockForm


# ─── Helpers ────────────────────────────────────────────────────────────────

def get_user_profile(user):
    profile, _ = UserProfile.objects.get_or_create(user=user, defaults={'role': 'student'})
    return profile


def is_admin(user):
    return hasattr(user, 'profile') and user.profile.role == 'admin'


# ─── Landing Page ───────────────────────────────────────────────────────────

def landing_view(request):
    """Public landing page for unauthenticated users."""
    if request.user.is_authenticated:
        return redirect('home')
    return render(request, 'canteen/landing.html')


# ─── Auth Views ─────────────────────────────────────────────────────────────

def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Welcome to SevenBite! Your account has been created.")
            return redirect('home')
    else:
        form = RegistrationForm()
    return render(request, 'registration/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('home')
        else:
            messages.error(request, "Invalid username or password.")
    return render(request, 'registration/login.html')


def logout_view(request):
    logout(request)
    return redirect('landing')


# ─── Common Home ────────────────────────────────────────────────────────────

@login_required
def home_view(request):
    profile = get_user_profile(request.user)
    if profile.role == 'admin':
        return redirect('admin_home')
    return redirect('student_home')


# ─── Student Views ──────────────────────────────────────────────────────────

@login_required
def student_home(request):
    profile = get_user_profile(request.user)
    locations = Location.objects.all()
    return render(request, 'canteen/student_home.html', {
        'profile': profile,
        'locations': locations,
    })


@login_required
def order_place(request, location_id):
    """Show order form for a specific location."""
    location = get_object_or_404(Location, pk=location_id)
    profile = get_user_profile(request.user)

    # Check if user already has a pending/active order
    existing = Order.objects.filter(
        user=request.user,
        status__in=['pending', 'active']
    ).first()

    if request.method == 'POST':
        form = OrderForm(request.POST)
        if form.is_valid():
            small = form.cleaned_data['small_box_qty']
            medium = form.cleaned_data['medium_box_qty']
            large = form.cleaned_data['large_box_qty']

            # Stock check
            if (small > location.small_box_stock or
                    medium > location.medium_box_stock or
                    large > location.large_box_stock):
                messages.error(request, "Not enough stock available for your selection.")
            elif existing:
                messages.error(request, "You already have an active or pending order. Please wait for it to be completed.")
            else:
                order = Order.objects.create(
                    user=request.user,
                    location=location,
                    small_box_qty=small,
                    medium_box_qty=medium,
                    large_box_qty=large,
                    status='pending'
                )
                # Deduct from stock
                location.small_box_stock -= small
                location.medium_box_stock -= medium
                location.large_box_stock -= large
                location.save()

                # Update sustainability score
                profile.sustainability_score += order.sustainability_score_impact
                profile.save()

                messages.success(request, f"Order placed! Your collection code is: {order.collection_code}")
                return redirect('my_orders')
    else:
        form = OrderForm()

    return render(request, 'canteen/order_place.html', {
        'location': location,
        'form': form,
        'profile': profile,
        'existing_order': existing,
    })


@login_required
def my_orders(request):
    """Show student's active and previous orders."""
    profile = get_user_profile(request.user)
    active_orders = Order.objects.filter(
        user=request.user,
        status__in=['pending', 'active']
    ).select_related('location').order_by('-order_date')

    previous_orders = Order.objects.filter(
        user=request.user,
        status__in=['completed', 'cancelled']
    ).select_related('location').order_by('-order_date')[:10]

    return render(request, 'canteen/my_orders.html', {
        'active_orders': active_orders,
        'previous_orders': previous_orders,
        'profile': profile,
    })


@login_required
def student_profile(request):
    """View and edit student profile."""
    profile = get_user_profile(request.user)
    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.email = request.POST.get('email', user.email)
        user.save()
        profile.phone_number = request.POST.get('phone_number', profile.phone_number)
        profile.save()
        messages.success(request, "Profile updated successfully.")
        return redirect('student_profile')
    return render(request, 'canteen/student_profile.html', {'profile': profile})


# ─── Admin Views ─────────────────────────────────────────────────────────────

@login_required
def admin_home(request):
    if not is_admin(request.user):
        return redirect('student_home')
    profile = get_user_profile(request.user)
    pending_count = Order.objects.filter(status='pending').count()
    locations = Location.objects.all()
    return render(request, 'canteen/admin_home.html', {
        'profile': profile,
        'pending_count': pending_count,
        'locations': locations,
    })


@login_required
def admin_orders(request):
    """Admin sees all pending orders to approve."""
    if not is_admin(request.user):
        return redirect('student_home')

    # Search/filter
    query = request.GET.get('q', '')
    status_filter = request.GET.get('status', 'pending')

    orders = Order.objects.select_related('user', 'location').order_by('-order_date')

    if query:
        orders = orders.filter(
            Q(user__username__icontains=query) |
            Q(collection_code__icontains=query) |
            Q(user__first_name__icontains=query)
        )
    if status_filter:
        orders = orders.filter(status=status_filter)

    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(orders, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'canteen/admin_orders.html', {
        'page_obj': page_obj,
        'query': query,
        'status_filter': status_filter,
        'profile': get_user_profile(request.user),
    })


@login_required
@require_POST
def approve_order(request, order_id):
    """Admin approves (activates) a pending order."""
    if not is_admin(request.user):
        return JsonResponse({'error': 'Forbidden'}, status=403)
    order = get_object_or_404(Order, pk=order_id)
    order.status = 'active'
    order.save()
    messages.success(request, f"Order #{order.pk} approved.")
    return redirect('admin_orders')


@login_required
@require_POST
def complete_order(request, order_id):
    """Admin marks order as completed."""
    if not is_admin(request.user):
        return JsonResponse({'error': 'Forbidden'}, status=403)
    order = get_object_or_404(Order, pk=order_id)
    order.status = 'completed'
    order.save()
    messages.success(request, f"Order #{order.pk} completed.")
    return redirect('admin_orders')


@login_required
def admin_stock(request):
    """Admin updates blind box stock at locations."""
    if not is_admin(request.user):
        return redirect('student_home')
    locations = Location.objects.all()

    if request.method == 'POST':
        location_id = request.POST.get('location_id')
        location = get_object_or_404(Location, pk=location_id)
        form = LocationStockForm(request.POST, instance=location)
        if form.is_valid():
            form.save()
            messages.success(request, f"Stock updated for {location.name}.")
            return redirect('admin_stock')
    else:
        form = LocationStockForm()

    return render(request, 'canteen/admin_stock.html', {
        'locations': locations,
        'form': form,
        'profile': get_user_profile(request.user),
    })


@login_required
def admin_profile(request):
    """Admin profile view."""
    if not is_admin(request.user):
        return redirect('student_home')
    profile = get_user_profile(request.user)
    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.email = request.POST.get('email', user.email)
        user.save()
        profile.phone_number = request.POST.get('phone_number', profile.phone_number)
        profile.save()
        messages.success(request, "Profile updated.")
        return redirect('admin_profile')
    return render(request, 'canteen/admin_profile.html', {'profile': profile})


# ─── AJAX / API ──────────────────────────────────────────────────────────────

@login_required
def api_location_stock(request, location_id):
    """Return current stock as JSON for dynamic updates."""
    location = get_object_or_404(Location, pk=location_id)
    return JsonResponse({
        'id': location.pk,
        'name': location.name,
        'small_box_stock': location.small_box_stock,
        'medium_box_stock': location.medium_box_stock,
        'large_box_stock': location.large_box_stock,
        'total_stock': location.total_stock,
    })


@login_required
def api_my_active_order(request):
    """Return the user's current active/pending order as JSON."""
    order = Order.objects.filter(
        user=request.user,
        status__in=['pending', 'active']
    ).select_related('location').first()

    if order:
        return JsonResponse({
            'has_order': True,
            'order_id': order.pk,
            'status': order.status,
            'location': order.location.name,
            'collection_code': order.collection_code,
            'boxes': order.box_summary,
        })
    return JsonResponse({'has_order': False})
