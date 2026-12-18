import csv
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q, F, Sum
from django.http import HttpResponse

from products.models import Product
from categories.models import Category
from .models import StockTransaction, CompanySetting
from .forms import StockAdjustmentForm, CompanySettingForm
from accounts.decorators import admin_required

@login_required
def stock_overview_view(request):
    tab = request.GET.get('tab', 'all')
    category_id = request.GET.get('category', '')
    query = request.GET.get('q', '').strip()
    per_page = int(request.GET.get('per_page', 10))

    products = Product.objects.select_related('category').all()

    # Tab filters
    if tab == 'low':
        products = products.filter(current_quantity__gt=0, current_quantity__lte=F('reorder_level'))
    elif tab == 'out':
        products = products.filter(current_quantity__lte=0)
    elif tab == 'in':
        products = products.filter(current_quantity__gt=F('reorder_level'))

    if category_id:
        products = products.filter(category_id=category_id)

    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(sku__icontains=query) |
            Q(barcode__icontains=query)
        )

    products = products.order_by('current_quantity', 'name')

    # Aggregates across entire catalog
    all_products = Product.objects.all()
    total_units = all_products.aggregate(total=Sum('current_quantity'))['total'] or 0
    total_value = sum(p.stock_value for p in all_products)
    low_stock_count = all_products.filter(current_quantity__gt=0, current_quantity__lte=F('reorder_level')).count()
    out_of_stock_count = all_products.filter(current_quantity__lte=0).count()

    paginator = Paginator(products, per_page)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.filter(status=Category.STATUS_ACTIVE)

    return render(request, 'inventory/stock_overview.html', {
        'page_obj': page_obj,
        'categories': categories,
        'tab': tab,
        'category_id': category_id,
        'query': query,
        'per_page': per_page,
        'total_units': total_units,
        'total_value': total_value,
        'low_stock_count': low_stock_count,
        'out_of_stock_count': out_of_stock_count,
        'total_products': all_products.count(),
    })

@login_required
def stock_adjustment_view(request):
    product_preselect = request.GET.get('product')

    if request.method == 'POST':
        form = StockAdjustmentForm(request.POST)
        if form.is_valid():
            product = form.cleaned_data['product']
            adj_type = form.cleaned_data['adjustment_type']
            qty = form.cleaned_data['quantity']
            reason = form.cleaned_data['reason']
            notes = form.cleaned_data['notes']

            with transaction.atomic():
                # Lock product record for update to prevent race conditions
                prod_locked = Product.objects.select_for_update().get(id=product.id)
                prev_qty = prod_locked.current_quantity

                # Determine direction of stock change
                if adj_type in ['stock_in', 'return_in']:
                    new_qty = prev_qty + qty
                    delta_qty = qty
                    tx_type = StockTransaction.TYPE_RETURN if adj_type == 'return_in' else StockTransaction.TYPE_ADJUSTMENT
                elif adj_type in ['stock_out', 'return_out']:
                    new_qty = prev_qty - qty
                    delta_qty = -qty
                    tx_type = StockTransaction.TYPE_ADJUSTMENT
                elif adj_type in ['damaged', 'expired']:
                    new_qty = prev_qty - qty
                    delta_qty = -qty
                    tx_type = StockTransaction.TYPE_DAMAGE
                elif adj_type == 'correction':
                    # For correction, qty represents the delta or target
                    # Here form requires positive qty, let's treat reason as defining direction
                    new_qty = prev_qty + qty
                    delta_qty = qty
                    tx_type = StockTransaction.TYPE_ADJUSTMENT

                if new_qty < 0:
                    messages.error(request, f"Error: Stock cannot become negative ({new_qty}).")
                    return render(request, 'inventory/stock_adjustment.html', {'form': form})

                prod_locked.current_quantity = new_qty
                prod_locked.save()

                # Record traceable stock transaction
                StockTransaction.objects.create(
                    product=prod_locked,
                    transaction_type=tx_type,
                    quantity=delta_qty,
                    previous_stock=prev_qty,
                    new_stock=new_qty,
                    reference=f"ADJ-{reason[:50]}",
                    user=request.user,
                    remarks=notes or f"Adjustment: {dict(StockAdjustmentForm.ADJUSTMENT_CHOICES).get(adj_type)}"
                )

            messages.success(
                request,
                f"Stock adjusted for '{product.name}'. Previous: {prev_qty}, New: {new_qty} units."
            )
            return redirect('inventory:stock_overview')
    else:
        initial = {}
        if product_preselect:
            try:
                initial['product'] = Product.objects.get(id=product_preselect)
            except Product.DoesNotExist:
                pass
        form = StockAdjustmentForm(initial=initial)

    return render(request, 'inventory/stock_adjustment.html', {
        'form': form,
    })

@login_required
def stock_transactions_view(request):
    query = request.GET.get('q', '').strip()
    product_id = request.GET.get('product', '')
    type_filter = request.GET.get('type', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    per_page = int(request.GET.get('per_page', 15))

    transactions = StockTransaction.objects.select_related('product', 'user').all()

    if query:
        transactions = transactions.filter(
            Q(product__name__icontains=query) |
            Q(product__sku__icontains=query) |
            Q(reference__icontains=query) |
            Q(remarks__icontains=query)
        )

    if product_id:
        transactions = transactions.filter(product_id=product_id)

    if type_filter:
        transactions = transactions.filter(transaction_type=type_filter)

    if date_from:
        transactions = transactions.filter(created_at__date__gte=date_from)
    if date_to:
        transactions = transactions.filter(created_at__date__lte=date_to)

    paginator = Paginator(transactions, per_page)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    products = Product.objects.filter(status=Product.STATUS_ACTIVE).order_by('name')

    return render(request, 'inventory/stock_transactions.html', {
        'page_obj': page_obj,
        'products': products,
        'query': query,
        'product_id': product_id,
        'type_filter': type_filter,
        'date_from': date_from,
        'date_to': date_to,
        'per_page': per_page,
        'total_count': transactions.count(),
        'type_choices': StockTransaction.TRANSACTION_TYPE_CHOICES,
    })

@login_required
def low_stock_view(request):
    """Dedicated low stock and out of stock monitor page"""
    out_of_stock = Product.objects.filter(current_quantity__lte=0).select_related('category').order_by('name')
    low_stock = Product.objects.filter(
        current_quantity__gt=0,
        current_quantity__lte=F('reorder_level')
    ).select_related('category').order_by('current_quantity')

    return render(request, 'inventory/low_stock.html', {
        'out_of_stock': out_of_stock,
        'low_stock': low_stock,
        'total_alerts': out_of_stock.count() + low_stock.count(),
    })

@login_required
def stock_export_csv_view(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="inventory_stock_levels.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'SKU', 'Product Name', 'Category', 'Unit', 'Current Quantity',
        'Reorder Level', 'Stock Status', 'Purchase Cost', 'Total Cost Value'
    ])

    products = Product.objects.select_related('category').all().order_by('name')
    for p in products:
        writer.writerow([
            p.sku,
            p.name,
            p.category.name,
            p.unit,
            p.current_quantity,
            p.reorder_level,
            p.stock_status,
            f"{p.purchase_price:.2f}",
            f"{p.stock_value:.2f}",
        ])
    return response

@login_required
def stock_transactions_export_csv_view(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="stock_transactions_audit_log.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'Transaction ID', 'Date & Time', 'Product SKU', 'Product Name',
        'Transaction Type', 'Quantity Changed', 'Previous Stock', 'New Stock',
        'Reference', 'Performed By', 'Remarks'
    ])

    transactions = StockTransaction.objects.select_related('product', 'user').all().order_by('-created_at')
    for t in transactions:
        writer.writerow([
            t.id,
            t.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            t.product.sku,
            t.product.name,
            t.get_transaction_type_display(),
            f"{t.quantity:+d}",
            t.previous_stock,
            t.new_stock,
            t.reference,
            t.user.username if t.user else 'System',
            t.remarks,
        ])
    return response

@admin_required
def settings_view(request):
    setting_obj = CompanySetting.get_settings()
    if request.method == 'POST':
        form = CompanySettingForm(request.POST, instance=setting_obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Company profile & system settings saved successfully.")
            return redirect('inventory:settings')
    else:
        form = CompanySettingForm(instance=setting_obj)

    return render(request, 'inventory/settings.html', {
        'form': form,
        'setting_obj': setting_obj,
    })
