from django.shortcuts import render
from django.contrib.auth.decorators import login_required

from .models import (
    TeacherProfile,
    Student,
    Subject,
    Section,
    TeachingAssignment,
    LessonPlan,
    Assessment,
    Grade,
    Attendance,
)

@login_required
def dashboard(request):
    total_students = Student.objects.count()
    total_teachers = TeacherProfile.objects.count()
    total_subjects = Subject.objects.count()

    my_subjects = Subject.objects.filter(
        teaching_assignments__teacher__user=request.user
    ).distinct()

    context = {
        "total_students": total_students,
        "total_teachers": total_teachers,
        "total_subjects": total_subjects,
        "my_subjects": my_subjects,
    }

    return render(request, "dashboard.html", context)

@login_required
def subjects(request):
    return render(request, "subjects.html")


@login_required
def lesson_plans(request):
    return render(request, "lesson_plans.html")


@login_required
def students(request):
    return render(request, "students.html")


@login_required
def grades(request):
    return render(request, "grades.html")


@login_required
def attendance(request):
    return render(request, "attendance.html")


@login_required
def settings(request):
    return render(request, "settings.html")
