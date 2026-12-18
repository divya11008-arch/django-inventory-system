import csv
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, F
from django.http import HttpResponse, JsonResponse
from .models import Product
from .forms import ProductForm
from categories.models import Category
from accounts.decorators import admin_required

@login_required
def product_list_view(request):
    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '')
    stock_status_filter = request.GET.get('stock_status', '')
    sort_by = request.GET.get('sort', 'name')
    per_page = int(request.GET.get('per_page', 10))

    products = Product.objects.select_related('category').all()

    # Search filter
    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(sku__icontains=query) |
            Q(barcode__icontains=query) |
            Q(description__icontains=query)
        )

    # Category filter
    if category_id:
        products = products.filter(category_id=category_id)

    # Stock status filter
    if stock_status_filter == 'out_of_stock':
        products = products.filter(current_quantity__lte=0)
    elif stock_status_filter == 'low_stock':
        products = products.filter(current_quantity__gt=0, current_quantity__lte=F('reorder_level'))
    elif stock_status_filter == 'in_stock':
        products = products.filter(current_quantity__gt=F('reorder_level'))

    # Sorting
    valid_sorts = {
        'name': 'name',
        '-name': '-name',
        'sku': 'sku',
        '-sku': '-sku',
        'quantity': 'current_quantity',
        '-quantity': '-current_quantity',
        'price': 'selling_price',
        '-price': '-selling_price',
    }
    products = products.order_by(valid_sorts.get(sort_by, 'name'))

    total_count = products.count()
    paginator = Paginator(products, per_page)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.filter(status=Category.STATUS_ACTIVE)

    return render(request, 'products/product_list.html', {
        'page_obj': page_obj,
        'categories': categories,
        'query': query,
        'category_id': category_id,
        'stock_status_filter': stock_status_filter,
        'sort_by': sort_by,
        'per_page': per_page,
        'total_count': total_count,
    })

@login_required
def product_detail_view(request, pk):
    product = get_object_or_404(Product.objects.select_related('category'), pk=pk)
    # Get recent stock transactions
    transactions = product.stock_transactions.select_related('user').order_by('-created_at')[:15]

    return render(request, 'products/product_detail.html', {
        'product': product,
        'transactions': transactions,
    })

@admin_required
def product_create_view(request):
    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            product = form.save()
            # If initial opening stock was entered, log an opening stock transaction
            if product.current_quantity > 0:
                from inventory.models import StockTransaction
                StockTransaction.objects.create(
                    product=product,
                    transaction_type='adjustment',
                    quantity=product.current_quantity,
                    previous_stock=0,
                    new_stock=product.current_quantity,
                    reference='OPENING-STOCK',
                    user=request.user,
                    remarks='Initial opening stock recorded at product creation.'
                )
            messages.success(request, f"Product '{product.name}' (SKU: {product.sku}) created successfully.")
            return redirect('products:detail', pk=product.pk)
    else:
        form = ProductForm()

    return render(request, 'products/product_form.html', {
        'form': form,
        'title': 'Add New Product',
        'is_edit': False,
    })

@admin_required
def product_edit_view(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, f"Product '{product.name}' updated successfully.")
            return redirect('products:detail', pk=product.pk)
    else:
        form = ProductForm(instance=product)

    return render(request, 'products/product_form.html', {
        'form': form,
        'title': f'Edit Product: {product.name}',
        'product': product,
        'is_edit': True,
    })

@admin_required
def product_delete_view(request, pk):
    product = get_object_or_404(Product, pk=pk)

    # Check if product is referenced in purchases or sales
    has_purchases = product.purchase_items.exists()
    has_sales = product.sale_items.exists()

    if request.method == 'POST':
        if has_purchases or has_sales:
            # Soft-deactivate to protect transactional integrity
            product.status = Product.STATUS_INACTIVE
            product.save()
            messages.warning(
                request,
                f"Product '{product.name}' has linked historical sales or purchase records. "
                f"To maintain accounting integrity, it was marked Inactive instead of permanently deleted."
            )
        else:
            name = product.name
            product.delete()
            messages.success(request, f"Product '{name}' was permanently deleted.")
        return redirect('products:list')

    return render(request, 'products/product_confirm_delete.html', {
        'product': product,
        'has_records': has_purchases or has_sales,
    })

@login_required
def product_export_csv_view(request):
    """Export filtered or all products as CSV"""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="products_inventory.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'Product ID', 'SKU', 'Product Name', 'Barcode', 'Category', 'Unit',
        'Purchase Cost Price', 'Selling Price', 'Current Stock', 'Reorder Level',
        'Stock Status', 'Total Stock Cost Value', 'Status'
    ])

    products = Product.objects.select_related('category').all().order_by('name')
    for p in products:
        writer.writerow([
            p.id,
            p.sku,
            p.name,
            p.barcode or '',
            p.category.name,
            p.unit,
            f"{p.purchase_price:.2f}",
            f"{p.selling_price:.2f}",
            p.current_quantity,
            p.reorder_level,
            p.stock_status,
            f"{p.stock_value:.2f}",
            p.get_status_display(),
        ])

    return response

@login_required
def product_api_lookup(request, pk):
    """API endpoint to get product details for dynamic purchase/sale item forms"""
    product = get_object_or_404(Product, pk=pk)
    return JsonResponse({
        'id': product.id,
        'name': product.name,
        'sku': product.sku,
        'unit': product.unit,
        'purchase_price': str(product.purchase_price),
        'selling_price': str(product.selling_price),
        'current_quantity': product.current_quantity,
        'reorder_level': product.reorder_level,
        'stock_status': product.stock_status,
    })
