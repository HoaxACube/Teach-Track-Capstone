from django.shortcuts import render
from django.contrib.auth.decorators import login_required


@login_required
def dashboard(request):
    return render(request, "dashboard.html")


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
