from django.db import models
from django.contrib.auth.models import User
from products.models import Product

class StockTransaction(models.Model):
    TYPE_PURCHASE = 'purchase'
    TYPE_SALE = 'sale'
    TYPE_ADJUSTMENT = 'adjustment'
    TYPE_RETURN = 'return'
    TYPE_DAMAGE = 'damage'
    TYPE_REVERSAL = 'cancellation_reversal'

    TRANSACTION_TYPE_CHOICES = [
        (TYPE_PURCHASE, 'Purchase (Stock In)'),
        (TYPE_SALE, 'Sale (Stock Out)'),
        (TYPE_ADJUSTMENT, 'Manual Stock Adjustment'),
        (TYPE_RETURN, 'Product Return'),
        (TYPE_DAMAGE, 'Damaged / Expired Write-off'),
        (TYPE_REVERSAL, 'Cancellation Reversal'),
    ]

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='stock_transactions')
    transaction_type = models.CharField(max_length=30, choices=TRANSACTION_TYPE_CHOICES)
    quantity = models.IntegerField(help_text="Positive for additions, negative for deductions")
    previous_stock = models.IntegerField()
    new_stock = models.IntegerField()
    reference = models.CharField(max_length=100, blank=True, help_text="e.g. PO number, Invoice number, or Adjustment reason")
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['product']),
            models.Index(fields=['transaction_type']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f"{self.get_transaction_type_display()} - {self.product.name} ({self.quantity:+d})"

    @property
    def is_addition(self):
        return self.quantity > 0

class CompanySetting(models.Model):
    company_name = models.CharField(max_length=150, default='Apex Inventory Solutions')
    email = models.EmailField(default='support@apexinventory.com')
    phone = models.CharField(max_length=30, default='+91 98765 43210')
    address = models.TextField(default='402 Tech Plaza, Sector 18, Cyber Hub, Gurugram, India')
    currency_symbol = models.CharField(max_length=10, default='₹')
    default_reorder_level = models.PositiveIntegerField(default=10)
    tax_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=18.00, help_text="GST / Tax percentage %")
    invoice_footer_note = models.TextField(default='Thank you for doing business with us! This is a computer generated invoice.')
    updated_at = models.DateTimeField(auto_now=True)

    @classmethod
    def get_settings(cls):
        obj, created = cls.objects.get_or_create(id=1)
        return obj

    def __str__(self):
        return self.company_name
