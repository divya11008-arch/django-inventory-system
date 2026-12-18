from django.db import models
from django.db.models import Sum

class Supplier(models.Model):
    STATUS_ACTIVE = 'active'
    STATUS_INACTIVE = 'inactive'
    STATUS_CHOICES = [
        (STATUS_ACTIVE, 'Active'),
        (STATUS_INACTIVE, 'Inactive'),
    ]

    name = models.CharField(max_length=150, unique=True, verbose_name="Supplier / Vendor Name")
    contact_person = models.CharField(max_length=100, blank=True, verbose_name="Contact Person")
    phone = models.CharField(max_length=20, verbose_name="Phone Number")
    email = models.EmailField(blank=True, verbose_name="Email Address")
    address = models.TextField(blank=True, verbose_name="Address")
    city = models.CharField(max_length=100, blank=True, verbose_name="City")
    notes = models.TextField(blank=True, verbose_name="Internal Notes")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    @property
    def total_purchases_count(self):
        return self.purchases.count()

    @property
    def total_purchases_amount(self):
        result = self.purchases.filter(status='received').aggregate(total=Sum('total_amount'))
        return result['total'] or 0
