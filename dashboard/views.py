import json
from decimal import Decimal
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, F, Q
from django.db.models.functions import TruncMonth
from django.utils import timezone
from datetime import timedelta

from products.models import Product
from categories.models import Category
from suppliers.models import Supplier
from purchases.models import Purchase
from sales.models import Sale
from inventory.models import StockTransaction

@login_required
def index_view(request):
    # 8 KPI Metric Cards
    total_products = Product.objects.count()
    total_categories = Category.objects.count()
    total_suppliers = Supplier.objects.count()

    total_stock_units = Product.objects.aggregate(total=Sum('current_quantity'))['total'] or 0

    total_purchase_amount = Purchase.objects.filter(
        status=Purchase.STATUS_RECEIVED
    ).aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')

    total_sales_amount = Sale.objects.filter(
        status=Sale.STATUS_COMPLETED
    ).aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')

    low_stock_products_count = Product.objects.filter(
        current_quantity__gt=0,
        current_quantity__lte=F('reorder_level')
    ).count()

    out_of_stock_products_count = Product.objects.filter(
        current_quantity__lte=0
    ).count()

    # Recent Records
    recent_purchases = Purchase.objects.select_related('supplier').order_by('-purchase_date', '-id')[:5]
    recent_sales = Sale.objects.select_related('created_by').order_by('-sale_date', '-id')[:5]
    recent_transactions = StockTransaction.objects.select_related('product', 'user').order_by('-created_at')[:8]

    low_stock_list = Product.objects.filter(
        current_quantity__gt=0,
        current_quantity__lte=F('reorder_level')
    ).select_related('category').order_by('current_quantity')[:5]

    out_of_stock_list = Product.objects.filter(
        current_quantity__lte=0
    ).select_related('category').order_by('name')[:5]

    # Chart 1 & 2: Monthly Sales & Monthly Purchases (Last 6 Months)
    today = timezone.now().date()
    six_months_ago = (today.replace(day=1) - timedelta(days=150)).replace(day=1)

    monthly_sales_qs = Sale.objects.filter(
        status=Sale.STATUS_COMPLETED,
        sale_date__gte=six_months_ago
    ).annotate(
        month=TruncMonth('sale_date')
    ).values('month').annotate(
        total=Sum('total_amount')
    ).order_by('month')

    monthly_purchases_qs = Purchase.objects.filter(
        status=Purchase.STATUS_RECEIVED,
        purchase_date__gte=six_months_ago
    ).annotate(
        month=TruncMonth('purchase_date')
    ).values('month').annotate(
        total=Sum('total_amount')
    ).order_by('month')

    # Build aligned monthly labels and values
    months_dict = {}
    current = six_months_ago
    while current <= today:
        m_key = current.strftime('%b %Y')
        months_dict[m_key] = {'sales': 0.0, 'purchases': 0.0}
        # Advance approximately 1 month
        if current.month == 12:
            current = current.replace(year=current.year + 1, month=1)
        else:
            current = current.replace(month=current.month + 1)

    for item in monthly_sales_qs:
        m_str = item['month'].strftime('%b %Y')
        if m_str in months_dict:
            months_dict[m_str]['sales'] = float(item['total'] or 0)

    for item in monthly_purchases_qs:
        m_str = item['month'].strftime('%b %Y')
        if m_str in months_dict:
            months_dict[m_str]['purchases'] = float(item['total'] or 0)

    chart_months = list(months_dict.keys())
    chart_sales_data = [months_dict[m]['sales'] for m in chart_months]
    chart_purchases_data = [months_dict[m]['purchases'] for m in chart_months]

    # Chart 3: Inventory by Category (Doughnut Chart)
    category_stock_qs = Category.objects.annotate(
        units=Sum('products__current_quantity'),
        prod_count=Count('products')
    ).filter(prod_count__gt=0).order_by('-units')[:8]

    category_labels = [c.name for c in category_stock_qs]
    category_data = [c.units or 0 for c in category_stock_qs]

    # Chart 4: Stock Movement (Incoming vs Outgoing vs Damaged)
    incoming_units = StockTransaction.objects.filter(
        transaction_type__in=[StockTransaction.TYPE_PURCHASE, StockTransaction.TYPE_RETURN],
        quantity__gt=0
    ).aggregate(total=Sum('quantity'))['total'] or 0

    outgoing_units = abs(StockTransaction.objects.filter(
        transaction_type=StockTransaction.TYPE_SALE,
        quantity__lt=0
    ).aggregate(total=Sum('quantity'))['total'] or 0)

    damaged_units = abs(StockTransaction.objects.filter(
        transaction_type=StockTransaction.TYPE_DAMAGE,
        quantity__lt=0
    ).aggregate(total=Sum('quantity'))['total'] or 0)

    movement_labels = ['Purchased In', 'Sold Out', 'Damaged / Write-off']
    movement_data = [incoming_units, outgoing_units, damaged_units]

    context = {
        'total_products': total_products,
        'total_categories': total_categories,
        'total_suppliers': total_suppliers,
        'total_stock_units': total_stock_units,
        'total_purchase_amount': total_purchase_amount,
        'total_sales_amount': total_sales_amount,
        'low_stock_products_count': low_stock_products_count,
        'out_of_stock_products_count': out_of_stock_products_count,

        'recent_purchases': recent_purchases,
        'recent_sales': recent_sales,
        'recent_transactions': recent_transactions,
        'low_stock_list': low_stock_list,
        'out_of_stock_list': out_of_stock_list,

        # Chart.js JSON payloads
        'chart_months_json': json.dumps(chart_months),
        'chart_sales_json': json.dumps(chart_sales_data),
        'chart_purchases_json': json.dumps(chart_purchases_data),
        'category_labels_json': json.dumps(category_labels),
        'category_data_json': json.dumps(category_data),
        'movement_labels_json': json.dumps(movement_labels),
        'movement_data_json': json.dumps(movement_data),
    }

    return render(request, 'dashboard/index.html', context)

def error_404_view(request, exception=None):
    return render(request, '404.html', status=404)

def error_500_view(request):
    return render(request, '500.html', status=500)
