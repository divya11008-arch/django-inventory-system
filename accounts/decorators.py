from functools import wraps
from django.contrib import messages
from django.shortcuts import redirect
from django.contrib.auth.decorators import login_required

def admin_required(view_func):
    """
    Decorator for views that checks that the user is logged in and has the Admin role.
    """
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if hasattr(request.user, 'profile') and request.user.profile.is_admin:
            return view_func(request, *args, **kwargs)
        if request.user.is_superuser:
            return view_func(request, *args, **kwargs)
        messages.error(request, "Access Denied: You need Administrator privileges to perform this action.")
        return redirect('dashboard:index')
    return _wrapped_view
