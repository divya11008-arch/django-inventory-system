import csv
from decimal import Decimal
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, F, Count, Q
from django.http import HttpResponse
from django.utils import timezone

from products.models import Product
from categories.models import Category
from suppliers.models import Supplier
from purchases.models import Purchase, PurchaseItem
from sales.models import Sale, SaleItem
from inventory.models import StockTransaction

@login_required
def reports_index_view(request):
    """Central hub for all system reports"""
    total_products = Product.objects.count()
    total_inventory_cost = sum(p.stock_value for p in Product.objects.all())
    total_sales = Sale.objects.filter(status=Sale.STATUS_COMPLETED).aggregate(total=Sum('total_amount'))['total'] or 0
    total_purchases = Purchase.objects.filter(status=Purchase.STATUS_RECEIVED).aggregate(total=Sum('total_amount'))['total'] or 0

    return render(request, 'reports/index.html', {
        'total_products': total_products,
        'total_inventory_cost': total_inventory_cost,
        'total_sales': total_sales,
        'total_purchases': total_purchases,
    })

@login_required
def inventory_report_view(request):
    category_id = request.GET.get('category', '')
    status_filter = request.GET.get('status', '')

    products = Product.objects.select_related('category').all().order_by('name')

    if category_id:
        products = products.filter(category_id=category_id)

    if status_filter == 'out':
        products = products.filter(current_quantity__lte=0)
    elif status_filter == 'low':
        products = products.filter(current_quantity__gt=0, current_quantity__lte=F('reorder_level'))
    elif status_filter == 'in':
        products = products.filter(current_quantity__gt=F('reorder_level'))

    total_units = products.aggregate(total=Sum('current_quantity'))['total'] or 0
    total_cost_val = sum(p.stock_value for p in products)
    total_retail_val = sum(p.retail_value for p in products)
    potential_profit = total_retail_val - total_cost_val

    categories = Category.objects.filter(status=Category.STATUS_ACTIVE)

    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="inventory_valuation_report.csv"'
        writer = csv.writer(response)
        writer.writerow(['SKU', 'Product Name', 'Category', 'Unit', 'Stock Qty', 'Cost Price (₹)', 'Selling Price (₹)', 'Stock Cost (₹)', 'Retail Value (₹)', 'Status'])
        for p in products:
            writer.writerow([p.sku, p.name, p.category.name, p.unit, p.current_quantity, f"{p.purchase_price:.2f}", f"{p.selling_price:.2f}", f"{p.stock_value:.2f}", f"{p.retail_value:.2f}", p.stock_status])
        return response

    return render(request, 'reports/inventory_report.html', {
        'products': products,
        'categories': categories,
        'category_id': category_id,
        'status_filter': status_filter,
        'total_units': total_units,
        'total_cost_val': total_cost_val,
        'total_retail_val': total_retail_val,
        'potential_profit': potential_profit,
        'is_printable': request.GET.get('print') == 'true',
    })

@login_required
def purchases_report_view(request):
    supplier_id = request.GET.get('supplier', '')
    status_filter = request.GET.get('status', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')

    purchases = Purchase.objects.select_related('supplier', 'created_by').all().order_by('-purchase_date')

    if supplier_id:
        purchases = purchases.filter(supplier_id=supplier_id)
    if status_filter:
        purchases = purchases.filter(status=status_filter)
    if date_from:
        purchases = purchases.filter(purchase_date__gte=date_from)
    if date_to:
        purchases = purchases.filter(purchase_date__lte=date_to)

    total_amount = purchases.aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')
    total_orders = purchases.count()

    suppliers = Supplier.objects.all().order_by('name')

    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="purchases_report.csv"'
        writer = csv.writer(response)
        writer.writerow(['PO Ref', 'Supplier', 'Date', 'Status', 'Total Units', 'Total Amount (₹)', 'Created By'])
        for p in purchases:
            writer.writerow([p.reference_no, p.supplier.name, p.purchase_date.strftime('%Y-%m-%d'), p.get_status_display(), p.total_units_count, f"{p.total_amount:.2f}", p.created_by.username if p.created_by else ''])
        return response

    return render(request, 'reports/purchases_report.html', {
        'purchases': purchases,
        'suppliers': suppliers,
        'supplier_id': supplier_id,
        'status_filter': status_filter,
        'date_from': date_from,
        'date_to': date_to,
        'total_amount': total_amount,
        'total_orders': total_orders,
        'is_printable': request.GET.get('print') == 'true',
    })

@login_required
def sales_report_view(request):
    payment_method = request.GET.get('payment_method', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')

    sales = Sale.objects.select_related('created_by').filter(status=Sale.STATUS_COMPLETED).order_by('-sale_date')

    if payment_method:
        sales = sales.filter(payment_method=payment_method)
    if date_from:
        sales = sales.filter(sale_date__gte=date_from)
    if date_to:
        sales = sales.filter(sale_date__lte=date_to)

    total_revenue = sales.aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')
    total_invoices = sales.count()

    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="sales_report.csv"'
        writer = csv.writer(response)
        writer.writerow(['Invoice No', 'Customer Name', 'Sale Date', 'Payment Method', 'Units Sold', 'Total Amount (₹)', 'Billed By'])
        for s in sales:
            writer.writerow([s.invoice_no, s.customer_name or 'Walk-in', s.sale_date.strftime('%Y-%m-%d'), s.get_payment_method_display(), s.total_units_count, f"{s.total_amount:.2f}", s.created_by.username if s.created_by else ''])
        return response

    return render(request, 'reports/sales_report.html', {
        'sales': sales,
        'payment_method': payment_method,
        'date_from': date_from,
        'date_to': date_to,
        'total_revenue': total_revenue,
        'total_invoices': total_invoices,
        'payment_choices': Sale.PAYMENT_CHOICES,
        'is_printable': request.GET.get('print') == 'true',
    })

@login_required
def profit_summary_report_view(request):
    """
    Gross Profit Summary:
    Sales Revenue - Cost of Goods Sold (COGS) = Estimated Gross Profit
    """
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')

    completed_sales = Sale.objects.filter(status=Sale.STATUS_COMPLETED)
    if date_from:
        completed_sales = completed_sales.filter(sale_date__gte=date_from)
    if date_to:
        completed_sales = completed_sales.filter(sale_date__lte=date_to)

    total_revenue = completed_sales.aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')

    # Calculate COGS: sum of (item.quantity * product.purchase_price)
    sale_items = SaleItem.objects.filter(sale__in=completed_sales).select_related('product')
    total_cogs = Decimal('0.00')
    for item in sale_items:
        total_cogs += item.quantity * item.product.purchase_price

    gross_profit = total_revenue - total_cogs
    margin_pct = (gross_profit / total_revenue * 100) if total_revenue > 0 else Decimal('0.00')

    # Top selling profitable products
    top_products = {}
    for item in sale_items:
        p_name = item.product.name
        if p_name not in top_products:
            top_products[p_name] = {'qty': 0, 'revenue': Decimal('0.00'), 'cost': Decimal('0.00')}
        top_products[p_name]['qty'] += item.quantity
        top_products[p_name]['revenue'] += item.subtotal
        top_products[p_name]['cost'] += item.quantity * item.product.purchase_price

    profit_product_list = []
    for name, data in top_products.items():
        p_profit = data['revenue'] - data['cost']
        profit_product_list.append({
            'name': name,
            'qty': data['qty'],
            'revenue': data['revenue'],
            'cost': data['cost'],
            'profit': p_profit,
        })
    profit_product_list.sort(key=lambda x: x['profit'], reverse=True)

    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="profit_summary_report.csv"'
        writer = csv.writer(response)
        writer.writerow(['Product Name', 'Quantity Sold', 'Sales Revenue (₹)', 'Cost of Goods (₹)', 'Estimated Gross Profit (₹)'])
        for p in profit_product_list:
            writer.writerow([p['name'], p['qty'], f"{p['revenue']:.2f}", f"{p['cost']:.2f}", f"{p['profit']:.2f}"])
        return response

    return render(request, 'reports/profit_summary.html', {
        'date_from': date_from,
        'date_to': date_to,
        'total_revenue': total_revenue,
        'total_cogs': total_cogs,
        'gross_profit': gross_profit,
        'margin_pct': margin_pct,
        'profit_product_list': profit_product_list[:15],
        'is_printable': request.GET.get('print') == 'true',
    })

@login_required
def stock_movement_report_view(request):
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    tx_type = request.GET.get('type', '')

    transactions = StockTransaction.objects.select_related('product', 'user').all().order_by('-created_at')

    if tx_type:
        transactions = transactions.filter(transaction_type=tx_type)
    if date_from:
        transactions = transactions.filter(created_at__date__gte=date_from)
    if date_to:
        transactions = transactions.filter(created_at__date__lte=date_to)

    total_in = transactions.filter(quantity__gt=0).aggregate(total=Sum('quantity'))['total'] or 0
    total_out = abs(transactions.filter(quantity__lt=0).aggregate(total=Sum('quantity'))['total'] or 0)

    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="stock_movement_report.csv"'
        writer = csv.writer(response)
        writer.writerow(['Date & Time', 'Product', 'Type', 'Quantity', 'Prev Stock', 'New Stock', 'Reference', 'User'])
        for t in transactions:
            writer.writerow([t.created_at.strftime('%Y-%m-%d %H:%M'), t.product.name, t.get_transaction_type_display(), f"{t.quantity:+d}", t.previous_stock, t.new_stock, t.reference, t.user.username if t.user else ''])
        return response

    return render(request, 'reports/stock_movement.html', {
        'transactions': transactions[:100],
        'date_from': date_from,
        'date_to': date_to,
        'tx_type': tx_type,
        'total_in': total_in,
        'total_out': total_out,
        'type_choices': StockTransaction.TRANSACTION_TYPE_CHOICES,
        'is_printable': request.GET.get('print') == 'true',
    })

@login_required
def supplier_report_view(request):
    suppliers = Supplier.objects.annotate(
        order_count=Count('purchases'),
        total_spent=Sum('purchases__total_amount')
    ).order_by('-total_spent')

    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="supplier_report.csv"'
        writer = csv.writer(response)
        writer.writerow(['Supplier Name', 'Contact Person', 'Phone', 'Email', 'City', 'Total Purchase Orders', 'Total Spent (₹)', 'Status'])
        for s in suppliers:
            writer.writerow([s.name, s.contact_person, s.phone, s.email, s.city, s.order_count, f"{s.total_spent or 0:.2f}", s.get_status_display()])
        return response

    return render(request, 'reports/supplier_report.html', {
        'suppliers': suppliers,
        'is_printable': request.GET.get('print') == 'true',
    })
