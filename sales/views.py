import csv
from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q, Sum
from django.http import HttpResponse

from .models import Sale, SaleItem, generate_invoice_no
from .forms import SaleHeaderForm
from products.models import Product
from inventory.models import StockTransaction
from accounts.decorators import admin_required

@login_required
def sale_list_view(request):
    query = request.GET.get('q', '').strip()
    payment_method = request.GET.get('payment_method', '')
    status_filter = request.GET.get('status', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    per_page = int(request.GET.get('per_page', 10))

    sales = Sale.objects.select_related('created_by').all()

    if query:
        sales = sales.filter(
            Q(invoice_no__icontains=query) |
            Q(customer_name__icontains=query) |
            Q(customer_phone__icontains=query) |
            Q(notes__icontains=query)
        )

    if payment_method:
        sales = sales.filter(payment_method=payment_method)

    if status_filter:
        sales = sales.filter(status=status_filter)

    if date_from:
        sales = sales.filter(sale_date__gte=date_from)
    if date_to:
        sales = sales.filter(sale_date__lte=date_to)

    total_revenue_sum = sales.filter(status=Sale.STATUS_COMPLETED).aggregate(total=Sum('total_amount'))['total'] or 0

    paginator = Paginator(sales, per_page)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'sales/sale_list.html', {
        'page_obj': page_obj,
        'query': query,
        'payment_method': payment_method,
        'status_filter': status_filter,
        'date_from': date_from,
        'date_to': date_to,
        'per_page': per_page,
        'total_count': sales.count(),
        'total_revenue_sum': total_revenue_sum,
        'payment_choices': Sale.PAYMENT_CHOICES,
        'status_choices': Sale.STATUS_CHOICES,
    })

@login_required
def sale_create_view(request):
    if request.method == 'POST':
        form = SaleHeaderForm(request.POST)

        product_ids = request.POST.getlist('product_id[]')
        quantities = request.POST.getlist('quantity[]')
        unit_prices = request.POST.getlist('unit_price[]')

        if not product_ids:
            messages.error(request, "Please add at least one product item to generate a sale.")
            return render(request, 'sales/sale_form.html', {
                'form': form,
                'products': Product.objects.filter(status=Product.STATUS_ACTIVE, current_quantity__gt=0).order_by('name'),
            })

        if form.is_valid():
            try:
                with transaction.atomic():
                    sale = form.save(commit=False)
                    sale.created_by = request.user
                    sale.total_amount = Decimal('0.00')
                    sale.status = Sale.STATUS_COMPLETED
                    sale.save()

                    total_calculated = Decimal('0.00')

                    for p_id, qty_str, price_str in zip(product_ids, quantities, unit_prices):
                        if not p_id or not qty_str or not price_str:
                            continue

                        prod = Product.objects.select_for_update().get(id=p_id)
                        qty = int(qty_str)
                        price = Decimal(str(price_str))

                        if qty <= 0:
                            raise ValueError(f"Quantity for '{prod.name}' must be at least 1.")

                        # Validate available stock - strictly prevent negative inventory
                        if prod.current_quantity < qty:
                            raise ValueError(
                                f"Insufficient stock for '{prod.name}'! "
                                f"Available in inventory: {prod.current_quantity} units, "
                                f"Requested: {qty} units."
                            )

                        subtotal = qty * price
                        total_calculated += subtotal

                        # Create line item
                        SaleItem.objects.create(
                            sale=sale,
                            product=prod,
                            quantity=qty,
                            unit_price=price,
                            subtotal=subtotal
                        )

                        # Deduct inventory stock
                        prev_stock = prod.current_quantity
                        new_stock = prev_stock - qty
                        prod.current_quantity = new_stock
                        prod.save()

                        # Record traceable audit transaction
                        cust = sale.customer_name or 'Walk-in Customer'
                        StockTransaction.objects.create(
                            product=prod,
                            transaction_type=StockTransaction.TYPE_SALE,
                            quantity=-qty,
                            previous_stock=prev_stock,
                            new_stock=new_stock,
                            reference=sale.invoice_no,
                            user=request.user,
                            remarks=f"Sale to {cust} via {sale.get_payment_method_display()}"
                        )

                    sale.total_amount = total_calculated
                    sale.save()

                messages.success(request, f"Sales invoice '{sale.invoice_no}' created and inventory updated successfully.")
                return redirect('sales:detail', pk=sale.pk)

            except Exception as e:
                messages.error(request, f"Sale Failed: {str(e)}")
    else:
        form = SaleHeaderForm(initial={'invoice_no': generate_invoice_no()})

    # Available products for sales (only in stock)
    products = Product.objects.filter(status=Product.STATUS_ACTIVE).order_by('name')

    return render(request, 'sales/sale_form.html', {
        'form': form,
        'products': products,
    })

@login_required
def sale_detail_view(request, pk):
    sale = get_object_or_404(
        Sale.objects.select_related('created_by').prefetch_related('items__product'),
        pk=pk
    )
    return render(request, 'sales/sale_detail.html', {
        'sale': sale,
    })

@login_required
def sale_invoice_view(request, pk):
    """Clean printable sales receipt and invoice layout"""
    sale = get_object_or_404(
        Sale.objects.select_related('created_by').prefetch_related('items__product'),
        pk=pk
    )
    return render(request, 'sales/sale_invoice.html', {
        'sale': sale,
    })

@admin_required
def sale_cancel_view(request, pk):
    sale = get_object_or_404(Sale.objects.prefetch_related('items__product'), pk=pk)

    if sale.status == Sale.STATUS_CANCELLED:
        messages.warning(request, f"Sales invoice '{sale.invoice_no}' is already cancelled.")
        return redirect('sales:detail', pk=sale.pk)

    if request.method == 'POST':
        cancellation_reason = request.POST.get('reason', 'Cancelled by administrator')

        with transaction.atomic():
            # Restore sold stock
            for item in sale.items.all():
                prod = Product.objects.select_for_update().get(id=item.product.id)
                prev_stock = prod.current_quantity
                new_stock = prev_stock + item.quantity
                prod.current_quantity = new_stock
                prod.save()

                # Record reversal transaction
                StockTransaction.objects.create(
                    product=prod,
                    transaction_type=StockTransaction.TYPE_REVERSAL,
                    quantity=item.quantity,
                    previous_stock=prev_stock,
                    new_stock=new_stock,
                    reference=f"CANCEL-{sale.invoice_no}",
                    user=request.user,
                    remarks=f"Sale cancellation stock restoration: {cancellation_reason}"
                )

            sale.status = Sale.STATUS_CANCELLED
            sale.notes += f"\n[Cancelled by {request.user.username}: {cancellation_reason}]"
            sale.save()

        messages.success(request, f"Sale invoice '{sale.invoice_no}' was cancelled and items were restored to inventory.")
        return redirect('sales:detail', pk=sale.pk)

    return render(request, 'sales/sale_confirm_cancel.html', {
        'sale': sale,
    })

@login_required
def sale_export_csv_view(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="sales_report.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'Invoice Number', 'Sale Date', 'Customer Name', 'Customer Phone',
        'Payment Method', 'Status', 'Total Items', 'Total Units Sold',
        'Total Invoice Amount', 'Cashier / User', 'Notes'
    ])

    sales = Sale.objects.select_related('created_by').all().order_by('-sale_date')
    for s in sales:
        writer.writerow([
            s.invoice_no,
            s.sale_date.strftime('%Y-%m-%d'),
            s.customer_name or 'Walk-in Customer',
            s.customer_phone or '',
            s.get_payment_method_display(),
            s.get_status_display(),
            s.total_items_count,
            s.total_units_count,
            f"{s.total_amount:.2f}",
            s.created_by.username if s.created_by else '',
            s.notes.replace('\n', ' '),
        ])
    return response
