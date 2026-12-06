from django.shortcuts import render, HttpResponse
from .decorators import staff_required

@staff_required
def staff_dashboard(request):
    # return render(request, '') # template_name latter at designing

    return HttpResponse("Welcome to Staff Dashboard!")

