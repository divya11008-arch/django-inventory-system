from django import forms
from products.models import Product
from .models import CompanySetting

class StockAdjustmentForm(forms.Form):
    ADJUSTMENT_CHOICES = [
        ('stock_in', 'Stock In (Increase Inventory)'),
        ('stock_out', 'Stock Out (Decrease Inventory)'),
        ('damaged', 'Damaged Goods Write-off (Decrease)'),
        ('expired', 'Expired Goods Write-off (Decrease)'),
        ('return_in', 'Customer Return (Increase)'),
        ('return_out', 'Return to Supplier (Decrease)'),
        ('correction', 'Inventory Audit Correction'),
    ]

    product = forms.ModelChoiceField(
        queryset=Product.objects.filter(status=Product.STATUS_ACTIVE).order_by('name'),
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'adjustment_product_select'}),
        empty_label="-- Select a Product --"
    )
    adjustment_type = forms.ChoiceField(
        choices=ADJUSTMENT_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    quantity = forms.IntegerField(
        min_value=1,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Quantity to adjust', 'min': '1'})
    )
    reason = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Annual physical count variance, Damaged in transit'})
    )
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Optional internal notes or remarks...'})
    )

    def clean(self):
        cleaned_data = super().clean()
        product = cleaned_data.get('product')
        adj_type = cleaned_data.get('adjustment_type')
        qty = cleaned_data.get('quantity')

        if product and qty:
            # If reducing stock, ensure stock does not become negative
            reducing_types = ['stock_out', 'damaged', 'expired', 'return_out']
            if adj_type in reducing_types and product.current_quantity < qty:
                raise forms.ValidationError(
                    f"Insufficient stock for '{product.name}'. Current stock is only {product.current_quantity} units, "
                    f"so you cannot reduce it by {qty} units."
                )
        return cleaned_data

class CompanySettingForm(forms.ModelForm):
    class Meta:
        model = CompanySetting
        fields = [
            'company_name', 'email', 'phone', 'address',
            'currency_symbol', 'default_reorder_level', 'tax_percentage', 'invoice_footer_note'
        ]
        widgets = {
            'company_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'currency_symbol': forms.TextInput(attrs={'class': 'form-control', 'style': 'max-width: 100px;'}),
            'default_reorder_level': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'tax_percentage': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'invoice_footer_note': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }
