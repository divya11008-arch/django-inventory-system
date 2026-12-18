import os
import secrets
import random
from decimal import Decimal
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from django.db import transaction

from accounts.models import UserProfile
from categories.models import Category
from suppliers.models import Supplier
from products.models import Product
from purchases.models import Purchase, PurchaseItem
from sales.models import Sale, SaleItem
from inventory.models import StockTransaction, CompanySetting

class Command(BaseCommand):
    help = 'Populates the database with realistic sample Indian business data for demonstration.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING("Starting sample data population..."))

        # 1. Company Settings
        setting = CompanySetting.get_settings()
        setting.company_name = "Apex Inventory Solutions"
        setting.email = "info@apexinventory.com"
        setting.phone = "+91 98200 12345"
        setting.address = "Plot 42, Electronics Complex, MIDC Industrial Area, Andheri East, Mumbai, Maharashtra 400093"
        setting.currency_symbol = "₹"
        setting.default_reorder_level = 10
        setting.save()
        self.stdout.write(self.style.SUCCESS("✓ Company settings configured."))

        # 2. Users (Admin & Staff) - Passwords read from environment variables or randomly generated
        admin_password = os.getenv('ADMIN_PASSWORD') or os.getenv('DJANGO_SUPERUSER_PASSWORD')
        admin_user, created = User.objects.get_or_create(username='admin', defaults={
            'email': os.getenv('ADMIN_EMAIL', 'admin@apexinventory.com'),
            'first_name': 'Aditya',
            'last_name': 'Sharma',
            'is_staff': True,
            'is_superuser': True,
        })
        if created or admin_password:
            if not admin_password:
                admin_password = secrets.token_urlsafe(12)
                self.stdout.write(self.style.WARNING(f"Generated temporary admin password: {admin_password}"))
            admin_user.set_password(admin_password)
            admin_user.is_active = True
            admin_user.save()
            admin_user.profile.role = UserProfile.ROLE_ADMIN
            admin_user.profile.phone = '+91 98200 11111'
            admin_user.profile.save()
        self.stdout.write(self.style.SUCCESS("✓ Admin user ready: username='admin'"))

        staff_password = os.getenv('STAFF_PASSWORD')
        staff_user, created = User.objects.get_or_create(username='staff', defaults={
            'email': os.getenv('STAFF_EMAIL', 'divya@apexinventory.com'),
            'first_name': 'Divya',
            'last_name': 'Patel',
            'is_staff': True,
            'is_superuser': False,
        })
        if created or staff_password:
            if not staff_password:
                staff_password = secrets.token_urlsafe(12)
                self.stdout.write(self.style.WARNING(f"Generated temporary staff password: {staff_password}"))
            staff_user.set_password(staff_password)
            staff_user.is_active = True
            staff_user.save()
            staff_user.profile.role = UserProfile.ROLE_STAFF
            staff_user.profile.phone = '+91 98200 22222'
            staff_user.profile.save()
        self.stdout.write(self.style.SUCCESS("✓ Staff user ready: username='staff'"))

        # 3. 8 Categories
        categories_data = [
            ("Computer Peripherals", "Input and output accessories for computers and laptops."),
            ("Office Stationery", "Daily desk supplies, notebooks, pens, and paper items."),
            ("Consumer Electronics", "Smart gadgets, chargers, audio, and portable tech."),
            ("Office Furniture", "Ergonomic chairs, desks, monitor stands, and storage."),
            ("Networking Equipment", "Routers, switches, ethernet cables, and adapters."),
            ("Storage Devices", "External SSDs, flash drives, and memory cards."),
            ("Mobile Accessories", "Phone cases, screen guards, cables, and power banks."),
            ("Electrical & Lighting", "LED desk lamps, surge protectors, extension boards, and bulbs."),
        ]

        cat_objs = {}
        for name, desc in categories_data:
            cat, _ = Category.objects.get_or_create(name=name, defaults={'description': desc, 'status': Category.STATUS_ACTIVE})
            cat_objs[name] = cat
        self.stdout.write(self.style.SUCCESS(f"✓ Created {len(cat_objs)} categories."))

        # 4. 10 Suppliers
        suppliers_data = [
            ("Apex Infotech Wholesale", "Rajesh Singhania", "+91 98111 23456", "rajesh@apexwholesale.in", "Mumbai", "Lamington Road, Grant Road"),
            ("Bharat Office Supplies Ltd.", "Amit Mehra", "+91 98222 34567", "sales@bharatoffice.com", "New Delhi", "Nehru Place IT Market"),
            ("Silicon Peripherals Pvt Ltd", "Kavita Rao", "+91 98333 45678", "kavita@siliconperipherals.in", "Bengaluru", "SP Road Tech Corridor"),
            ("Royal Ergonomic Furniture", "Vikram Rathore", "+91 98444 56789", "orders@royalfurniture.co.in", "Chennai", "Mount Road Industrial Estate"),
            ("Metro Electronics Hub", "Sunil Deshmukh", "+91 98555 67890", "sunil@metroelectronics.org", "Hyderabad", "Secunderabad Electronics Market"),
            ("Zen Power & Electricals", "Hardik Shah", "+91 98666 78901", "hardik@zenpower.in", "Ahmedabad", "Relief Road Commercial Center"),
            ("Horizon Memory & Storage", "Pooja Kulkarni", "+91 98777 89012", "pooja@horizonstorage.com", "Pune", "JM Road Business Plaza"),
            ("Surya Paper & Stationery", "Anand Ganguly", "+91 98888 90123", "sales@suryastationery.com", "Kolkata", "Burrabazar Trading Market"),
            ("Prime Tech Networks", "Manish Verma", "+91 98999 01234", "contact@primetech.co.in", "Jaipur", "MI Road Trade Towers"),
            ("Shiva Connectivity Solutions", "Deepak Patel", "+91 98101 12345", "deepak@shivaconnect.in", "Surat", "Ring Road Textile & Tech Hub"),
        ]

        supp_objs = []
        for name, person, phone, email, city, address in suppliers_data:
            supp, _ = Supplier.objects.get_or_create(
                name=name,
                defaults={
                    'contact_person': person,
                    'phone': phone,
                    'email': email,
                    'city': city,
                    'address': address,
                    'status': Supplier.STATUS_ACTIVE,
                }
            )
            supp_objs.append(supp)
        self.stdout.write(self.style.SUCCESS(f"✓ Created {len(supp_objs)} suppliers."))

        # 5. 20 Realistic Products
        # (Included varying stock levels: in stock, low stock, out of stock)
        products_data = [
            ("Wireless Optical Mouse", "ELEC-MOU-001", "Computer Peripherals", "Pcs", Decimal("350.00"), Decimal("699.00"), 45, 10),
            ("Mechanical Gaming Keyboard", "ELEC-KEY-002", "Computer Peripherals", "Pcs", Decimal("1200.00"), Decimal("2299.00"), 28, 8),
            ("Braided USB-C Fast Cable (2M)", "CBL-USBC-003", "Mobile Accessories", "Pcs", Decimal("90.00"), Decimal("249.00"), 120, 25),
            ("Ergonomic Aluminium Laptop Stand", "ACC-LST-004", "Office Furniture", "Pcs", Decimal("650.00"), Decimal("1299.00"), 35, 10),
            ("24-Inch IPS Full HD Monitor", "ELEC-MON-005", "Computer Peripherals", "Pcs", Decimal("6200.00"), Decimal("8999.00"), 14, 5),
            ("Hardcover Executive Notebook (200p)", "STAT-NBK-006", "Office Stationery", "Pcs", Decimal("85.00"), Decimal("199.00"), 85, 20),
            ("Gel Ink Pen Box (Set of 10)", "STAT-PEN-007", "Office Stationery", "Box", Decimal("110.00"), Decimal("220.00"), 60, 15),
            ("Ergonomic High-Back Office Chair", "FURN-CHR-008", "Office Furniture", "Pcs", Decimal("4500.00"), Decimal("7499.00"), 12, 5),
            ("12W Smart LED Desk Bulb", "ELEC-LED-009", "Electrical & Lighting", "Pcs", Decimal("140.00"), Decimal("299.00"), 50, 15),
            ("20000mAh Fast Charging Power Bank", "MOB-PB-010", "Mobile Accessories", "Pcs", Decimal("850.00"), Decimal("1599.00"), 4, 10), # Low stock
            ("1TB Portable External SSD USB 3.2", "STOR-SSD-011", "Storage Devices", "Pcs", Decimal("4100.00"), Decimal("6499.00"), 22, 6),
            ("Wi-Fi 6 Dual-Band Gigabit Router", "NET-RTR-012", "Networking Equipment", "Pcs", Decimal("1800.00"), Decimal("2999.00"), 18, 5),
            ("Cat6 Ethernet Cable (15m Patch)", "NET-ETH-013", "Networking Equipment", "Pcs", Decimal("120.00"), Decimal("299.00"), 65, 15),
            ("64GB High-Speed USB 3.0 Flash Drive", "STOR-USB-014", "Storage Devices", "Pcs", Decimal("220.00"), Decimal("449.00"), 3, 15), # Low stock
            ("Multi-Plug Spike Guard & Surge Protector", "ELEC-SURG-015", "Electrical & Lighting", "Pcs", Decimal("280.00"), Decimal("599.00"), 32, 8),
            ("Noise-Cancelling USB Office Headset", "ELEC-HDS-016", "Computer Peripherals", "Pcs", Decimal("750.00"), Decimal("1499.00"), 20, 8),
            ("A4 Copy Printing Paper (500 Sheets)", "STAT-PPR-017", "Office Stationery", "Box", Decimal("190.00"), Decimal("320.00"), 0, 20), # Out of stock
            ("Wireless Presenter Pointer Laser", "ELEC-PRS-018", "Computer Peripherals", "Pcs", Decimal("400.00"), Decimal("899.00"), 15, 5),
            ("Adjustable Footrest for Desk", "FURN-FTR-019", "Office Furniture", "Pcs", Decimal("450.00"), Decimal("999.00"), 0, 8), # Out of stock
            ("Magnetic Car Dashboard Phone Mount", "MOB-MNT-020", "Mobile Accessories", "Pcs", Decimal("120.00"), Decimal("349.00"), 6, 12), # Low stock
        ]

        prod_objs = []
        for name, sku, cat_name, unit, p_price, s_price, qty, reorder in products_data:
            cat = cat_objs[cat_name]
            prod, created = Product.objects.get_or_create(
                sku=sku,
                defaults={
                    'name': name,
                    'category': cat,
                    'unit': unit,
                    'purchase_price': p_price,
                    'selling_price': s_price,
                    'current_quantity': qty,
                    'reorder_level': reorder,
                    'status': Product.STATUS_ACTIVE,
                    'description': f"Premium quality {name}. Suitable for home and office use."
                }
            )
            prod_objs.append(prod)
            if created and qty > 0:
                StockTransaction.objects.create(
                    product=prod,
                    transaction_type=StockTransaction.TYPE_ADJUSTMENT,
                    quantity=qty,
                    previous_stock=0,
                    new_stock=qty,
                    reference="INITIAL-STOCK",
                    user=admin_user,
                    remarks="Initial opening inventory balance."
                )

        self.stdout.write(self.style.SUCCESS(f"✓ Created {len(prod_objs)} products."))

        # 6. 15 Realistic Purchases distributed over last 5 months
        today = timezone.now().date()
        base_date = today - timedelta(days=140)

        for i in range(1, 16):
            p_date = base_date + timedelta(days=i * 9)
            supp = random.choice(supp_objs)
            ref_no = f"PO-{p_date.strftime('%Y%m')}-{i:04d}"

            if not Purchase.objects.filter(reference_no=ref_no).exists():
                purchase = Purchase.objects.create(
                    reference_no=ref_no,
                    supplier=supp,
                    purchase_date=p_date,
                    status=Purchase.STATUS_RECEIVED,
                    notes=f"Quarterly supply stock batch #{i}. Payment net 30 days.",
                    created_by=admin_user,
                    total_amount=Decimal('0.00')
                )

                # Select 2-4 products for this purchase
                selected_prods = random.sample(prod_objs, random.randint(2, 4))
                p_total = Decimal('0.00')

                for prod in selected_prods:
                    qty = random.randint(5, 25)
                    price = prod.purchase_price
                    subtotal = qty * price
                    p_total += subtotal

                    PurchaseItem.objects.create(
                        purchase=purchase,
                        product=prod,
                        quantity=qty,
                        unit_price=price,
                        subtotal=subtotal
                    )

                    # Log stock transaction for historical chart data
                    StockTransaction.objects.create(
                        product=prod,
                        transaction_type=StockTransaction.TYPE_PURCHASE,
                        quantity=qty,
                        previous_stock=prod.current_quantity,
                        new_stock=prod.current_quantity + qty,
                        reference=purchase.reference_no,
                        user=admin_user,
                        remarks=f"Purchase order from {supp.name}",
                        created_at=timezone.now() - timedelta(days=(today - p_date).days)
                    )

                purchase.total_amount = p_total
                purchase.save()

        self.stdout.write(self.style.SUCCESS("✓ Created 15 purchase orders with items and stock logs."))

        # 7. 20 Realistic Sales distributed over last 5 months
        customers = [
            ("Vikram Malhotra", "+91 98210 54321"),
            ("Sunita Iyer", "+91 98320 65432"),
            ("Rohan Das", "+91 98430 76543"),
            ("Pooja Nair", "+91 98540 87654"),
            ("Sanjay Deshmukh", "+91 98650 98765"),
            ("Ananya Sengupta", "+91 98760 12345"),
            ("Gaurav Bansal", "+91 98870 23456"),
            ("Meera Joshi", "+91 98980 34567"),
            ("Rajeev Kapoor", "+91 98190 45678"),
            ("Neha Agrawal", "+91 98201 56789"),
            ("Tarun Verma", "+91 98312 67890"),
            ("Walk-in Customer", ""),
        ]

        payment_methods = [
            Sale.PAYMENT_UPI, Sale.PAYMENT_CARD, Sale.PAYMENT_CASH,
            Sale.PAYMENT_BANK, Sale.PAYMENT_UPI
        ]

        for j in range(1, 21):
            s_date = base_date + timedelta(days=j * 7)
            inv_no = f"INV-{s_date.strftime('%Y%m')}-{j:04d}"
            cust_name, cust_phone = random.choice(customers)
            pay_method = random.choice(payment_methods)

            if not Sale.objects.filter(invoice_no=inv_no).exists():
                sale = Sale.objects.create(
                    invoice_no=inv_no,
                    sale_date=s_date,
                    customer_name=cust_name,
                    customer_phone=cust_phone,
                    payment_method=pay_method,
                    status=Sale.STATUS_COMPLETED,
                    notes=f"Retail invoice #{j}. Customer paid via {pay_method.upper()}.",
                    created_by=random.choice([admin_user, staff_user]),
                    total_amount=Decimal('0.00')
                )

                selected_prods = random.sample([p for p in prod_objs if p.current_quantity > 0], random.randint(1, 3))
                s_total = Decimal('0.00')

                for prod in selected_prods:
                    qty = random.randint(1, 4)
                    price = prod.selling_price
                    subtotal = qty * price
                    s_total += subtotal

                    SaleItem.objects.create(
                        sale=sale,
                        product=prod,
                        quantity=qty,
                        unit_price=price,
                        subtotal=subtotal
                    )

                    # Log stock transaction for historical chart data
                    StockTransaction.objects.create(
                        product=prod,
                        transaction_type=StockTransaction.TYPE_SALE,
                        quantity=-qty,
                        previous_stock=prod.current_quantity + qty,
                        new_stock=prod.current_quantity,
                        reference=sale.invoice_no,
                        user=sale.created_by,
                        remarks=f"Sale to {cust_name} ({pay_method})",
                        created_at=timezone.now() - timedelta(days=(today - s_date).days)
                    )

                sale.total_amount = s_total
                sale.save()

        self.stdout.write(self.style.SUCCESS("✓ Created 20 sales transactions with line items and stock logs."))
        self.stdout.write(self.style.SUCCESS("🎉 Sample data generation completed successfully!"))
