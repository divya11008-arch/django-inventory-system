from django import forms
from django.utils import timezone
from .models import Sale

class SaleHeaderForm(forms.ModelForm):
    class Meta:
        model = Sale
        fields = ['invoice_no', 'sale_date', 'customer_name', 'customer_phone', 'payment_method', 'notes']
        widgets = {
            'invoice_no': forms.TextInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'sale_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'customer_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Walk-in Customer / Client Name'}),
            'customer_phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '10-digit mobile number'}),
            'payment_method': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Optional invoice notes...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.initial.get('sale_date'):
            self.initial['sale_date'] = timezone.now().date()
