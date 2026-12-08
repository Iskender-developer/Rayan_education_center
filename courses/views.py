from django.core.paginator import Paginator
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_POST

from accounts.decorators import staff_required
from django.db.models import Q, ProtectedError

from .models import Course
from .forms import CourseCreationForm, CourseEditForm

@staff_required
def course_list(request):
    all_courses = Course.objects.all().order_by('-created_at')

    query = (request.GET.get('search') or '').strip()
    course_type = (request.GET.get('course_type') or '').strip()
    status = (request.GET.get('status') or '').strip()

    if query:
        all_courses = all_courses.filter(
            Q(title__icontains=query) | Q(short_description__icontains=query)
        )

    if course_type in Course.CourseType.values:
        all_courses = all_courses.filter(course_type=course_type)

    if status in Course.Status.values:
        all_courses = all_courses.filter(status=status)

    paginator = Paginator(all_courses, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    params = request.GET.copy()
    params.pop('page', None)

    return render(request, 'courses/course_list.html', {
        'courses': page_obj,
        'query': query,
        'selected_type': course_type,
        'selected_status': status,
        'querystring': params.urlencode(),
        'course_types': Course.CourseType.choices,
        'statuses': Course.Status.choices,
    })


@staff_required
def course_create(request):
    if request.method == 'POST':
        form = CourseCreationForm(request.POST, request.FILES)

        if form.is_valid():
            course = form.save(commit=False)

            course.created_by = request.user

            course.save()
            messages.success(request, "Course has been created successfully!")
            return redirect('course_list')
    else:
        form = CourseCreationForm()

    return render(request, 'courses/course_create.html', {'form': form})

@staff_required
def course_edit(request, pk):
    course_to_change = get_object_or_404(Course, pk=pk)

    if request.method == 'POST':
        form = CourseEditForm(request.POST, request.FILES, instance=course_to_change)

        if form.is_valid():
            form.save()
            messages.success(request, "Course has been updated successfully!")
            return redirect('course_list')

    else:
        form = CourseEditForm(instance=course_to_change)

    return render(request, 'courses/course_edit.html', {'form': form})

@staff_required
@require_POST
def course_delete(request, pk):
    course_to_delete = get_object_or_404(Course, pk=pk)

    try:
        course_to_delete.delete()
        messages.success(request, "Course deleted successfully!")

    except ProtectedError:
        messages.error(
            request,
            "This course cannot be deleted because students are enrolled in it. "
            "Unpublish it instead."
        )

    return redirect('course_list')

@staff_required
def course_delete_confirm(request, pk):
    course = get_object_or_404(Course, pk=pk)

    return render(
        request,
        'courses/course_confirm_delete.html',
        {'course': course}
    )

