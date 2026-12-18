import uuid
from django.db import models
from django.contrib.auth.models import User
from suppliers.models import Supplier
from products.models import Product

def generate_purchase_ref():
    from django.utils import timezone
    date_str = timezone.now().strftime('%Y%m%d')
    unique_suffix = uuid.uuid4().hex[:4].upper()
    return f"PO-{date_str}-{unique_suffix}"

class Purchase(models.Model):
    STATUS_RECEIVED = 'received'
    STATUS_PENDING = 'pending'
    STATUS_CANCELLED = 'cancelled'

    STATUS_CHOICES = [
        (STATUS_RECEIVED, 'Received (Stock Added)'),
        (STATUS_PENDING, 'Ordered / Pending'),
        (STATUS_CANCELLED, 'Cancelled (Reversed)'),
    ]

    reference_no = models.CharField(
        max_length=50,
        unique=True,
        default=generate_purchase_ref,
        verbose_name="PO Reference Number"
    )
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name='purchases')
    purchase_date = models.DateField(verbose_name="Purchase Date")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_RECEIVED)
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0.00)
    notes = models.TextField(blank=True, verbose_name="Notes / Terms")
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='purchases')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-purchase_date', '-id']
        indexes = [
            models.Index(fields=['reference_no']),
            models.Index(fields=['purchase_date']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"{self.reference_no} - {self.supplier.name}"

    @property
    def total_items_count(self):
        return self.items.count()

    @property
    def total_units_count(self):
        return sum(item.quantity for item in self.items.all())

class PurchaseItem(models.Model):
    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='purchase_items')
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    subtotal = models.DecimalField(max_digits=14, decimal_places=2)

    def save(self, *args, **kwargs):
        self.subtotal = self.quantity * self.unit_price
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.product.name} x {self.quantity} @ {self.unit_price}"
