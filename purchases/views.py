import csv
from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q, Sum
from django.http import HttpResponse

from .models import Purchase, PurchaseItem, generate_purchase_ref
from .forms import PurchaseHeaderForm
from products.models import Product
from suppliers.models import Supplier
from inventory.models import StockTransaction
from accounts.decorators import admin_required

@login_required
def purchase_list_view(request):
    query = request.GET.get('q', '').strip()
    supplier_id = request.GET.get('supplier', '')
    status_filter = request.GET.get('status', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    per_page = int(request.GET.get('per_page', 10))

    purchases = Purchase.objects.select_related('supplier', 'created_by').all()

    if query:
        purchases = purchases.filter(
            Q(reference_no__icontains=query) |
            Q(supplier__name__icontains=query) |
            Q(notes__icontains=query)
        )

    if supplier_id:
        purchases = purchases.filter(supplier_id=supplier_id)

    if status_filter:
        purchases = purchases.filter(status=status_filter)

    if date_from:
        purchases = purchases.filter(purchase_date__gte=date_from)
    if date_to:
        purchases = purchases.filter(purchase_date__lte=date_to)

    total_amount_sum = purchases.aggregate(total=Sum('total_amount'))['total'] or 0

    paginator = Paginator(purchases, per_page)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    suppliers = Supplier.objects.filter(status=Supplier.STATUS_ACTIVE).order_by('name')

    return render(request, 'purchases/purchase_list.html', {
        'page_obj': page_obj,
        'suppliers': suppliers,
        'query': query,
        'supplier_id': supplier_id,
        'status_filter': status_filter,
        'date_from': date_from,
        'date_to': date_to,
        'per_page': per_page,
        'total_count': purchases.count(),
        'total_amount_sum': total_amount_sum,
        'status_choices': Purchase.STATUS_CHOICES,
    })

@login_required
def purchase_create_view(request):
    if request.method == 'POST':
        form = PurchaseHeaderForm(request.POST)

        # Get dynamic item lists from form submission
        product_ids = request.POST.getlist('product_id[]')
        quantities = request.POST.getlist('quantity[]')
        unit_prices = request.POST.getlist('unit_price[]')

        if not product_ids:
            messages.error(request, "Please add at least one product item to the purchase order.")
            return render(request, 'purchases/purchase_form.html', {
                'form': form,
                'products': Product.objects.filter(status=Product.STATUS_ACTIVE).order_by('name'),
            })

        if form.is_valid():
            try:
                with transaction.atomic():
                    purchase = form.save(commit=False)
                    purchase.created_by = request.user
                    purchase.total_amount = Decimal('0.00')
                    purchase.save()

                    total_calculated = Decimal('0.00')

                    for p_id, qty_str, price_str in zip(product_ids, quantities, unit_prices):
                        if not p_id or not qty_str or not price_str:
                            continue

                        prod = Product.objects.select_for_update().get(id=p_id)
                        qty = int(qty_str)
                        price = Decimal(str(price_str))

                        if qty <= 0:
                            raise ValueError(f"Quantity for {prod.name} must be greater than zero.")
                        if price < Decimal('0.00'):
                            raise ValueError(f"Price for {prod.name} cannot be negative.")

                        subtotal = qty * price
                        total_calculated += subtotal

                        PurchaseItem.objects.create(
                            purchase=purchase,
                            product=prod,
                            quantity=qty,
                            unit_price=price,
                            subtotal=subtotal
                        )

                        # If status is received, immediately increase inventory stock
                        if purchase.status == Purchase.STATUS_RECEIVED:
                            prev_stock = prod.current_quantity
                            new_stock = prev_stock + qty
                            prod.current_quantity = new_stock
                            prod.save()

                            # Record audit transaction
                            StockTransaction.objects.create(
                                product=prod,
                                transaction_type=StockTransaction.TYPE_PURCHASE,
                                quantity=qty,
                                previous_stock=prev_stock,
                                new_stock=new_stock,
                                reference=purchase.reference_no,
                                user=request.user,
                                remarks=f"Purchase from {purchase.supplier.name}"
                            )

                    purchase.total_amount = total_calculated
                    purchase.save()

                messages.success(request, f"Purchase order '{purchase.reference_no}' created successfully.")
                return redirect('purchases:detail', pk=purchase.pk)

            except Exception as e:
                messages.error(request, f"Error processing purchase: {str(e)}")
    else:
        form = PurchaseHeaderForm(initial={'reference_no': generate_purchase_ref()})

    products = Product.objects.filter(status=Product.STATUS_ACTIVE).order_by('name')

    return render(request, 'purchases/purchase_form.html', {
        'form': form,
        'products': products,
    })

@login_required
def purchase_detail_view(request, pk):
    purchase = get_object_or_404(
        Purchase.objects.select_related('supplier', 'created_by').prefetch_related('items__product'),
        pk=pk
    )
    return render(request, 'purchases/purchase_detail.html', {
        'purchase': purchase,
    })

@login_required
def purchase_invoice_view(request, pk):
    """Clean printable purchase order invoice"""
    purchase = get_object_or_404(
        Purchase.objects.select_related('supplier', 'created_by').prefetch_related('items__product'),
        pk=pk
    )
    return render(request, 'purchases/purchase_invoice.html', {
        'purchase': purchase,
    })

@admin_required
def purchase_cancel_view(request, pk):
    purchase = get_object_or_404(Purchase.objects.prefetch_related('items__product'), pk=pk)

    if purchase.status == Purchase.STATUS_CANCELLED:
        messages.warning(request, f"Purchase order '{purchase.reference_no}' is already cancelled.")
        return redirect('purchases:detail', pk=purchase.pk)

    if request.method == 'POST':
        cancellation_reason = request.POST.get('reason', 'Cancelled by administrator')

        with transaction.atomic():
            # If stock was already received, reverse the stock addition
            if purchase.status == Purchase.STATUS_RECEIVED:
                for item in purchase.items.all():
                    prod = Product.objects.select_for_update().get(id=item.product.id)
                    prev_stock = prod.current_quantity
                    new_stock = prev_stock - item.quantity

                    if new_stock < 0:
                        messages.error(
                            request,
                            f"Cannot cancel purchase: Stock for '{prod.name}' would fall below zero "
                            f"(Current: {prev_stock}, Required deduction: {item.quantity}). "
                            f"Some units may have already been sold."
                        )
                        return redirect('purchases:detail', pk=purchase.pk)

                    prod.current_quantity = new_stock
                    prod.save()

                    # Record reversal in audit log
                    StockTransaction.objects.create(
                        product=prod,
                        transaction_type=StockTransaction.TYPE_REVERSAL,
                        quantity=-item.quantity,
                        previous_stock=prev_stock,
                        new_stock=new_stock,
                        reference=f"CANCEL-{purchase.reference_no}",
                        user=request.user,
                        remarks=f"Purchase cancellation reversal: {cancellation_reason}"
                    )

            purchase.status = Purchase.STATUS_CANCELLED
            purchase.notes += f"\n[Cancelled by {request.user.username}: {cancellation_reason}]"
            purchase.save()

        messages.success(request, f"Purchase order '{purchase.reference_no}' was cancelled and stock was safely reversed.")
        return redirect('purchases:detail', pk=purchase.pk)

    return render(request, 'purchases/purchase_confirm_cancel.html', {
        'purchase': purchase,
    })

@login_required
def purchase_export_csv_view(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="purchases_report.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'PO Reference', 'Supplier Name', 'Purchase Date', 'Status',
        'Total Items', 'Total Units', 'Total Amount', 'Created By', 'Notes'
    ])

    purchases = Purchase.objects.select_related('supplier', 'created_by').all().order_by('-purchase_date')
    for p in purchases:
        writer.writerow([
            p.reference_no,
            p.supplier.name,
            p.purchase_date.strftime('%Y-%m-%d'),
            p.get_status_display(),
            p.total_items_count,
            p.total_units_count,
            f"{p.total_amount:.2f}",
            p.created_by.username if p.created_by else '',
            p.notes.replace('\n', ' '),
        ])
    return response
