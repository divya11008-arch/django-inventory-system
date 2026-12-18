import uuid
from django.db import models
from django.contrib.auth.models import User
from products.models import Product

def generate_invoice_no():
    from django.utils import timezone
    date_str = timezone.now().strftime('%Y%m%d')
    unique_suffix = uuid.uuid4().hex[:4].upper()
    return f"INV-{date_str}-{unique_suffix}"

class Sale(models.Model):
    STATUS_COMPLETED = 'completed'
    STATUS_CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (STATUS_COMPLETED, 'Completed'),
        (STATUS_CANCELLED, 'Cancelled (Restored)'),
    ]

    PAYMENT_CASH = 'cash'
    PAYMENT_UPI = 'upi'
    PAYMENT_CARD = 'card'
    PAYMENT_BANK = 'bank_transfer'
    PAYMENT_CREDIT = 'credit'
    PAYMENT_CHOICES = [
        (PAYMENT_CASH, 'Cash'),
        (PAYMENT_UPI, 'UPI / QR Code'),
        (PAYMENT_CARD, 'Debit / Credit Card'),
        (PAYMENT_BANK, 'Bank Transfer / NEFT'),
        (PAYMENT_CREDIT, 'Credit / On Account'),
    ]

    invoice_no = models.CharField(
        max_length=50,
        unique=True,
        default=generate_invoice_no,
        verbose_name="Invoice Number"
    )
    sale_date = models.DateField(verbose_name="Sale Date")
    customer_name = models.CharField(max_length=150, blank=True, verbose_name="Customer Name")
    customer_phone = models.CharField(max_length=20, blank=True, verbose_name="Customer Phone")
    payment_method = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default=PAYMENT_CASH)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_COMPLETED)
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0.00)
    notes = models.TextField(blank=True, verbose_name="Notes / Remarks")
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='sales')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-sale_date', '-id']
        indexes = [
            models.Index(fields=['invoice_no']),
            models.Index(fields=['sale_date']),
            models.Index(fields=['status']),
            models.Index(fields=['payment_method']),
        ]

    def __str__(self):
        cust = self.customer_name if self.customer_name else 'Walk-in Customer'
        return f"{self.invoice_no} - {cust} (₹{self.total_amount:.2f})"

    @property
    def total_items_count(self):
        return self.items.count()

    @property
    def total_units_count(self):
        return sum(item.quantity for item in self.items.all())

class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='sale_items')
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    subtotal = models.DecimalField(max_digits=14, decimal_places=2)

    def save(self, *args, **kwargs):
        self.subtotal = self.quantity * self.unit_price
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.product.name} x {self.quantity} @ {self.unit_price}"
