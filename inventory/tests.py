from decimal import Decimal
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse

from categories.models import Category
from suppliers.models import Supplier
from products.models import Product
from purchases.models import Purchase, PurchaseItem
from sales.models import Sale, SaleItem
from inventory.models import StockTransaction, CompanySetting

class InventorySystemFunctionalTests(TestCase):
    def setUp(self):
        self.client = Client()

        # Create Admin
        self.admin = User.objects.create_superuser(
            username='admin_test',
            email='admin@test.com',
            password='password123'
        )
        self.admin.profile.role = 'admin'
        self.admin.profile.save()

        # Create Staff
        self.staff = User.objects.create_user(
            username='staff_test',
            email='staff@test.com',
            password='password123'
        )
        self.staff.profile.role = 'staff'
        self.staff.profile.save()

        # Category & Supplier
        self.category = Category.objects.create(name='Electronics')
        self.supplier = Supplier.objects.create(name='Vendor 1', phone='9876543210')

        # Product
        self.product = Product.objects.create(
            name='Test Mouse',
            sku='TEST-MOU-01',
            category=self.category,
            purchase_price=Decimal('100.00'),
            selling_price=Decimal('200.00'),
            current_quantity=20,
            reorder_level=5
        )

    def test_unauthenticated_redirect(self):
        """Unauthenticated user should be redirected to login"""
        response = self.client.get(reverse('dashboard:index'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_dashboard_renders_for_authenticated_user(self):
        self.client.login(username='admin_test', password='password123')
        response = self.client.get(reverse('dashboard:index'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Inventory Dashboard')

    def test_stock_status_calculation(self):
        # In stock
        self.assertEqual(self.product.stock_status, 'In Stock')

        # Low stock
        self.product.current_quantity = 5
        self.assertEqual(self.product.stock_status, 'Low Stock')

        # Out of stock
        self.product.current_quantity = 0
        self.assertEqual(self.product.stock_status, 'Out of Stock')

    def test_purchase_creation_increases_stock(self):
        self.client.login(username='admin_test', password='password123')
        prev_qty = self.product.current_quantity # 20

        response = self.client.post(reverse('purchases:create'), {
            'reference_no': 'PO-TEST-001',
            'supplier': self.supplier.id,
            'purchase_date': '2026-11-23',
            'status': 'received',
            'notes': 'Test PO',
            'product_id[]': [self.product.id],
            'quantity[]': ['10'],
            'unit_price[]': ['100.00'],
        })

        self.assertEqual(response.status_code, 302)
        self.product.refresh_from_db()
        self.assertEqual(self.product.current_quantity, prev_qty + 10)

        # Verify transaction log
        tx = StockTransaction.objects.filter(reference='PO-TEST-001').first()
        self.assertIsNotNone(tx)
        self.assertEqual(tx.quantity, 10)
        self.assertEqual(tx.new_stock, prev_qty + 10)

    def test_sales_creation_reduces_stock_and_prevents_negative(self):
        self.client.login(username='staff_test', password='password123')
        prev_qty = self.product.current_quantity # 20

        # Valid Sale of 5 units
        response = self.client.post(reverse('sales:create'), {
            'invoice_no': 'INV-TEST-001',
            'sale_date': '2026-11-23',
            'customer_name': 'Test Buyer',
            'customer_phone': '9876543210',
            'payment_method': 'cash',
            'notes': 'Retail bill',
            'product_id[]': [self.product.id],
            'quantity[]': ['5'],
            'unit_price[]': ['200.00'],
        })

        self.assertEqual(response.status_code, 302)
        self.product.refresh_from_db()
        self.assertEqual(self.product.current_quantity, prev_qty - 5)

        # Attempt invalid sale exceeding stock (attempting 50 when only 15 left)
        response = self.client.post(reverse('sales:create'), {
            'invoice_no': 'INV-TEST-002',
            'sale_date': '2026-11-23',
            'customer_name': 'Test Buyer',
            'payment_method': 'cash',
            'product_id[]': [self.product.id],
            'quantity[]': ['50'],
            'unit_price[]': ['200.00'],
        })
        self.product.refresh_from_db()
        # Stock should NOT have been deducted
        self.assertEqual(self.product.current_quantity, 15)

    def test_reports_views_render(self):
        self.client.login(username='admin_test', password='password123')
        report_urls = [
            'reports:index',
            'reports:inventory',
            'reports:purchases',
            'reports:sales',
            'reports:profit_summary',
            'reports:stock_movement',
            'reports:suppliers',
        ]
        for url_name in report_urls:
            resp = self.client.get(reverse(url_name))
            self.assertEqual(resp.status_code, 200, f"Report {url_name} failed to return 200")
