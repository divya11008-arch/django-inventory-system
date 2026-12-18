from django.db.models import F
from products.models import Product
from .models import CompanySetting

def global_inventory_context(request):
    """
    Context processor providing system-wide inventory notification badges,
    low-stock alerts, and company settings to all templates.
    """
    if not request.user.is_authenticated:
        return {}

    try:
        settings_obj = CompanySetting.get_settings()
    except Exception:
        settings_obj = None

    try:
        out_of_stock_count = Product.objects.filter(current_quantity__lte=0).count()
        low_stock_count = Product.objects.filter(
            current_quantity__gt=0,
            current_quantity__lte=F('reorder_level')
        ).count()
        total_alerts = out_of_stock_count + low_stock_count

        recent_alerts = Product.objects.filter(
            current_quantity__lte=F('reorder_level')
        ).select_related('category').order_by('current_quantity')[:5]

    except Exception:
        out_of_stock_count = 0
        low_stock_count = 0
        total_alerts = 0
        recent_alerts = []

    return {
        'company_settings': settings_obj,
        'currency_symbol': settings_obj.currency_symbol if settings_obj else '₹',
        'out_of_stock_count': out_of_stock_count,
        'low_stock_count': low_stock_count,
        'total_inventory_alerts': total_alerts,
        'recent_inventory_alerts': recent_alerts,
    }
