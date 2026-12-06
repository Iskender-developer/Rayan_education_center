from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from functools import wraps


def staff_required(view_func):

    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):

        profile = request.user

        if profile.role in ['STAFF', 'SUPERADMIN']:
           return view_func(request, *args, **kwargs)
        raise PermissionDenied

    return wrapper