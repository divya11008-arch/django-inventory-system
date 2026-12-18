from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Count, Sum
from .models import Supplier
from .forms import SupplierForm
from accounts.decorators import admin_required

@login_required
def supplier_list_view(request):
    query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '')

    suppliers = Supplier.objects.annotate(
        purchases_count=Count('purchases')
    ).order_by('name')

    if query:
        suppliers = suppliers.filter(
            Q(name__icontains=query) |
            Q(contact_person__icontains=query) |
            Q(phone__icontains=query) |
            Q(email__icontains=query) |
            Q(city__icontains=query)
        )

    if status_filter:
        suppliers = suppliers.filter(status=status_filter)

    per_page = int(request.GET.get('per_page', 10))
    paginator = Paginator(suppliers, per_page)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'suppliers/supplier_list.html', {
        'page_obj': page_obj,
        'query': query,
        'status_filter': status_filter,
        'per_page': per_page,
        'total_count': suppliers.count(),
    })

@login_required
def supplier_detail_view(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    purchases = supplier.purchases.all().order_by('-purchase_date', '-id')
    total_spent = purchases.filter(status='received').aggregate(total=Sum('total_amount'))['total'] or 0

    return render(request, 'suppliers/supplier_detail.html', {
        'supplier': supplier,
        'purchases': purchases[:20],
        'total_spent': total_spent,
    })

@admin_required
def supplier_create_view(request):
    if request.method == 'POST':
        form = SupplierForm(request.POST)
        if form.is_valid():
            supplier = form.save()
            messages.success(request, f"Supplier '{supplier.name}' added successfully.")
            return redirect('suppliers:detail', pk=supplier.pk)
    else:
        form = SupplierForm()

    return render(request, 'suppliers/supplier_form.html', {
        'form': form,
        'title': 'Add New Supplier',
        'is_edit': False,
    })

@admin_required
def supplier_edit_view(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    if request.method == 'POST':
        form = SupplierForm(request.POST, instance=supplier)
        if form.is_valid():
            form.save()
            messages.success(request, f"Supplier '{supplier.name}' updated successfully.")
            return redirect('suppliers:detail', pk=supplier.pk)
    else:
        form = SupplierForm(instance=supplier)

    return render(request, 'suppliers/supplier_form.html', {
        'form': form,
        'title': f'Edit Supplier: {supplier.name}',
        'supplier': supplier,
        'is_edit': True,
    })

@admin_required
def supplier_delete_view(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    purchases_count = supplier.purchases.count()

    if purchases_count > 0:
        # Deactivate instead of deleting to preserve historical records
        if request.method == 'POST':
            supplier.status = Supplier.STATUS_INACTIVE
            supplier.save()
            messages.warning(
                request,
                f"Supplier '{supplier.name}' has {purchases_count} linked purchase orders. "
                f"To maintain historical integrity, the supplier has been deactivated instead of permanently deleted."
            )
            return redirect('suppliers:list')
    else:
        if request.method == 'POST':
            name = supplier.name
            supplier.delete()
            messages.success(request, f"Supplier '{name}' was permanently deleted.")
            return redirect('suppliers:list')

    return render(request, 'suppliers/supplier_confirm_delete.html', {
        'supplier': supplier,
        'purchases_count': purchases_count,
    })
