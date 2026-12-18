from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal
from categories.models import Category

class Product(models.Model):
    UNIT_CHOICES = [
        ('Pcs', 'Pieces (Pcs)'),
        ('Box', 'Box'),
        ('Kg', 'Kilogram (Kg)'),
        ('Ltr', 'Liter (Ltr)'),
        ('Mtr', 'Meter (Mtr)'),
        ('Set', 'Set'),
        ('Pkt', 'Packet (Pkt)'),
        ('Roll', 'Roll'),
    ]

    STATUS_ACTIVE = 'active'
    STATUS_INACTIVE = 'inactive'
    STATUS_CHOICES = [
        (STATUS_ACTIVE, 'Active'),
        (STATUS_INACTIVE, 'Inactive'),
    ]

    name = models.CharField(max_length=200, verbose_name="Product Name")
    sku = models.CharField(max_length=50, unique=True, verbose_name="SKU / Item Code")
    barcode = models.CharField(max_length=100, blank=True, null=True, verbose_name="Barcode / UPC")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='products', verbose_name="Category")
    description = models.TextField(blank=True, verbose_name="Description")
    unit = models.CharField(max_length=20, choices=UNIT_CHOICES, default='Pcs')

    purchase_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name="Purchase Cost Price (₹)"
    )
    selling_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name="Retail Selling Price (₹)"
    )

    current_quantity = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Current Quantity in Stock"
    )
    reorder_level = models.PositiveIntegerField(
        default=10,
        verbose_name="Reorder Level (Alert Threshold)"
    )

    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        indexes = [
            models.Index(fields=['sku']),
            models.Index(fields=['name']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"{self.name} ({self.sku})"

    @property
    def stock_status(self):
        """
        Stock Status Logic:
        If quantity == 0: Out of Stock
        If quantity <= reorder_level: Low Stock
        Otherwise: In Stock
        """
        if self.current_quantity <= 0:
            return "Out of Stock"
        elif self.current_quantity <= self.reorder_level:
            return "Low Stock"
        return "In Stock"

    @property
    def stock_status_badge(self):
        status = self.stock_status
        if status == "Out of Stock":
            return "badge-out-of-stock"
        elif status == "Low Stock":
            return "badge-low-stock"
        return "badge-in-stock"

    @property
    def stock_value(self):
        """Total inventory value based on purchase cost"""
        return self.current_quantity * self.purchase_price

    @property
    def retail_value(self):
        """Total inventory value based on selling price"""
        return self.current_quantity * self.selling_price

    @property
    def profit_margin_per_unit(self):
        return self.selling_price - self.purchase_price
