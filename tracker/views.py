from django import forms
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.shortcuts import render, redirect

from .models import ClassOffering, Student


def home(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    return render(request, "landing.html")


class StudentRegisterForm(forms.Form):
    student_id = forms.CharField(max_length=20)
    password1 = forms.CharField(widget=forms.PasswordInput, label="Password")
    password2 = forms.CharField(widget=forms.PasswordInput, label="Confirm password")

    def clean(self):
        data = super().clean()
        sid = (data.get("student_id") or "").strip()
        p1, p2 = data.get("password1"), data.get("password2")

        try:
            student = Student.objects.get(student_id=sid)
        except Student.DoesNotExist:
            raise forms.ValidationError("That student ID isn't in the system. Ask the registrar.")
        if student.user_id:
            raise forms.ValidationError("This student ID is already registered. Try logging in.")
        if p1 != p2:
            raise forms.ValidationError("Passwords don't match.")
        if p1:
            validate_password(p1)

        data["student"] = student
        return data


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = StudentRegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        student = form.cleaned_data["student"]
        user = get_user_model().objects.create_user(
            username=student.student_id,
            password=form.cleaned_data["password1"],
            first_name=student.first_name,
            last_name=student.last_name,
        )
        student.user = user
        student.save()
        login(request, user)
        return redirect("dashboard")
    return render(request, "register.html", {"form": form})


def get_offerings(user):
    """Classes this user is allowed to see."""
    qs = ClassOffering.objects.select_related("subject", "section", "teacher")
    student = Student.objects.filter(user=user).first()
    if student:
        return qs.filter(section=student.section), student
    if user.is_superuser:
        return qs, None
    return qs.filter(teacher=user), None


@login_required
def dashboard(request):
    offerings, student = get_offerings(request.user)
    return render(request, "dashboard.html", {"offerings": offerings, "student": student})


@login_required
def subjects(request):
    offerings, student = get_offerings(request.user)
    return render(request, "subjects.html", {"offerings": offerings, "student": student})


@login_required
def students(request):
    if Student.objects.filter(user=request.user).exists():
        return redirect("dashboard")   # students can't browse other students
    qs = Student.objects.select_related("section")
    if not request.user.is_superuser:
        qs = qs.filter(section__classoffering__teacher=request.user).distinct()
    return render(request, "students.html", {"students": qs})


@login_required
def grades(request):
    return render(request, "grades.html")


@login_required
def attendance(request):
    return render(request, "attendance.html")