from django import forms

from .models import Course

class CourseCreationForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = (
            'title',
            'short_description',
            'full_description',
            'thumbnail',
            'course_type',
            'price',
            'status',
        )

class CourseEditForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = (
            'title',
            'short_description',
            'full_description',
            'thumbnail',
            'course_type',
            'price',
            'status',
        )