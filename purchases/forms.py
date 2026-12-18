from django import forms
from django.utils import timezone
from .models import Purchase
from suppliers.models import Supplier

class PurchaseHeaderForm(forms.ModelForm):
    class Meta:
        model = Purchase
        fields = ['reference_no', 'supplier', 'purchase_date', 'status', 'notes']
        widgets = {
            'reference_no': forms.TextInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'supplier': forms.Select(attrs={'class': 'form-select', 'id': 'supplier_select'}),
            'purchase_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Payment terms, invoice reference, etc.'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['supplier'].queryset = Supplier.objects.filter(status=Supplier.STATUS_ACTIVE).order_by('name')
        if not self.initial.get('purchase_date'):
            self.initial['purchase_date'] = timezone.now().date()
