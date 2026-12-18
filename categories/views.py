from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Count
from .models import Category
from .forms import CategoryForm
from accounts.decorators import admin_required

@login_required
def category_list_view(request):
    query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '')

    categories = Category.objects.annotate(total_prods=Count('products')).order_by('name')

    if query:
        categories = categories.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query)
        )

    if status_filter:
        categories = categories.filter(status=status_filter)

    per_page = int(request.GET.get('per_page', 10))
    paginator = Paginator(categories, per_page)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'categories/category_list.html', {
        'page_obj': page_obj,
        'query': query,
        'status_filter': status_filter,
        'per_page': per_page,
        'total_count': categories.count(),
    })

@admin_required
def category_create_view(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            category = form.save()
            messages.success(request, f"Category '{category.name}' created successfully.")
            return redirect('categories:list')
    else:
        form = CategoryForm()

    return render(request, 'categories/category_form.html', {
        'form': form,
        'title': 'Add New Category',
        'is_edit': False,
    })

@admin_required
def category_edit_view(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, f"Category '{category.name}' updated successfully.")
            return redirect('categories:list')
    else:
        form = CategoryForm(instance=category)

    return render(request, 'categories/category_form.html', {
        'form': form,
        'title': f'Edit Category: {category.name}',
        'category': category,
        'is_edit': True,
    })

@admin_required
def category_delete_view(request, pk):
    category = get_object_or_404(Category, pk=pk)
    product_count = category.products.count()

    if product_count > 0:
        messages.error(
            request,
            f"Cannot delete category '{category.name}' because {product_count} product(s) are associated with it. "
            f"Please reassign or delete the products first."
        )
        return redirect('categories:list')

    if request.method == 'POST':
        cat_name = category.name
        category.delete()
        messages.success(request, f"Category '{cat_name}' has been deleted successfully.")
        return redirect('categories:list')

    return render(request, 'categories/category_confirm_delete.html', {
        'category': category,
    })
