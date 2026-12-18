from django import forms
from decimal import Decimal
from .models import Product
from categories.models import Category

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            'name', 'sku', 'barcode', 'category', 'description', 'unit',
            'purchase_price', 'selling_price', 'current_quantity', 'reorder_level', 'status'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Wireless Mouse'}),
            'sku': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. ELEC-MOU-001'}),
            'barcode': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 8901234567890 (optional)'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Specifications, model number, etc.'}),
            'unit': forms.Select(attrs={'class': 'form-select'}),
            'purchase_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'selling_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'current_quantity': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'reorder_level': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only show active categories when creating/editing
        self.fields['category'].queryset = Category.objects.filter(status=Category.STATUS_ACTIVE)

    def clean_sku(self):
        sku = self.cleaned_data.get('sku', '').strip().upper()
        qs = Product.objects.filter(sku__iexact=sku)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError(f"The SKU '{sku}' is already assigned to another product. SKU must be unique.")
        return sku

    def clean_current_quantity(self):
        qty = self.cleaned_data.get('current_quantity')
        if qty is not None and qty < 0:
            raise forms.ValidationError("Current quantity cannot be negative.")
        return qty

    def clean_purchase_price(self):
        price = self.cleaned_data.get('purchase_price')
        if price is not None and price < Decimal('0.00'):
            raise forms.ValidationError("Purchase price cannot be negative.")
        return price

    def clean_selling_price(self):
        price = self.cleaned_data.get('selling_price')
        if price is not None and price < Decimal('0.00'):
            raise forms.ValidationError("Selling price cannot be negative.")
        return price

    def clean(self):
        cleaned_data = super().clean()
        p_price = cleaned_data.get('purchase_price')
        s_price = cleaned_data.get('selling_price')

        if p_price is not None and s_price is not None:
            if s_price < p_price:
                self.add_error('selling_price', "Notice: Selling price is less than purchase cost price!")
        return cleaned_data
