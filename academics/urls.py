from django.urls import path
from . import views

urlpatterns = [
    path('student_list/', views.student_list, name='student_list'),
    path('students/create/', views.student_create, name='student_create'),
    path('students/<int:pk>/edit/', views.student_edit, name='student_edit'),
    path("students/<int:pk>/groups/", views.student_group_manage, name="student_group_manage"),
    path("students/<int:pk>/groups/<int:membership_id>/deactivate/", views.student_group_deactivate, name="student_group_deactivate"),
    path("students/group/create/", views.create_group, name="group_create"),
]
