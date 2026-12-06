from django.shortcuts import render
from django.contrib.auth import get_user_model
from accounts.decorators import staff_required
from django.core.paginator import Paginator
from django.db.models import Q

User = get_user_model()

@staff_required
def student_list(request):
    users = User.objects.filter(role="STUDENT").order_by('username')

    query = (request.GET.get('search') or "").strip()

    if query:
        users = users.filter(Q(username__icontains = query) | Q(first_name__icontains = query) | Q(last_name__icontains = query))

    paginator = Paginator(users, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'academics/student_list.html', {'page_obj': page_obj, "search_query": query,})


