from django.shortcuts import render, redirect
from django.contrib.auth import get_user_model
from accounts.decorators import staff_required
from django.core.paginator import Paginator
from django.db.models import Q

from .models import Group, GroupMembership
from .forms import StudentCreationForm
User = get_user_model()

@staff_required
def student_list(request):
    users = User.objects.filter(role="STUDENT").order_by('username')
    groups = Group.objects.all()
    selected_group = None

    query = (request.GET.get('search') or "").strip()
    group_id = request.GET.get('group')

    if query:
        users = users.filter(Q(username__icontains = query) | Q(first_name__icontains = query) | Q(last_name__icontains = query))

    if group_id:
        selected_group = Group.objects.filter(pk=group_id).first()

        if selected_group:
            users = users.filter(
                group_memberships__group=selected_group,
                group_memberships__is_active=True
            )

    paginator = Paginator(users, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'academics/student_list.html', {'page_obj': page_obj,
    'search_query': query,
    'groups': groups,
    'selected_group': selected_group,})

@staff_required
def student_create(request):
    form = StudentCreationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('student_list')

    return render(request, '', {'form': form})