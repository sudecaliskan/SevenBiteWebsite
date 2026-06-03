from django.db import models
from django.contrib.auth.models import User
import random
import string


class UserProfile(models.Model):
    """Extended profile for each user."""
    ROLE_CHOICES = [('student', 'Student'), ('admin', 'Admin')]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone_number = models.CharField(max_length=20, blank=True)
    sustainability_score = models.IntegerField(default=0)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='student')

    def __str__(self):
        return f"{self.user.get_full_name()} ({self.role})"


class Location(models.Model):
    """A cafe/venue where blind boxes can be picked up."""
    name = models.CharField(max_length=100)
    location_id = models.CharField(max_length=20, unique=True)
    small_box_stock = models.IntegerField(default=0)
    medium_box_stock = models.IntegerField(default=0)
    large_box_stock = models.IntegerField(default=0)
    image_name = models.CharField(max_length=100, blank=True)  # for static image reference

    def __str__(self):
        return self.name

    @property
    def total_stock(self):
        return self.small_box_stock + self.medium_box_stock + self.large_box_stock


class Order(models.Model):
    """A blind box order placed by a student."""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('active', 'Active / Ready'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    location = models.ForeignKey(Location, on_delete=models.CASCADE, related_name='orders')
    small_box_qty = models.IntegerField(default=0)
    medium_box_qty = models.IntegerField(default=0)
    large_box_qty = models.IntegerField(default=0)
    sustainability_score_impact = models.IntegerField(default=0)
    order_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    collection_code = models.CharField(max_length=8, blank=True)

    def save(self, *args, **kwargs):
        if not self.collection_code:
            self.collection_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        if not self.sustainability_score_impact:
            total = self.small_box_qty + self.medium_box_qty + self.large_box_qty
            self.sustainability_score_impact = total * 10
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Order #{self.pk} by {self.user.username} at {self.location.name}"

    @property
    def box_summary(self):
        parts = []
        if self.small_box_qty: parts.append(f"{self.small_box_qty}x Small")
        if self.medium_box_qty: parts.append(f"{self.medium_box_qty}x Medium")
        if self.large_box_qty: parts.append(f"{self.large_box_qty}x Large")
        return ', '.join(parts) if parts else 'No boxes'

    @property
    def total_boxes(self):
        return self.small_box_qty + self.medium_box_qty + self.large_box_qty
