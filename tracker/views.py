from urllib import request

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.contrib.auth.models import User
from django.contrib import messages
from django.db import transaction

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
    from django.utils import timezone

    total_students = Student.objects.count()
    total_teachers = TeacherProfile.objects.count()
    total_subjects = Subject.objects.count()

    my_subjects = Subject.objects.filter(
        teaching_assignments__teacher__user=request.user
    ).distinct()

    today = timezone.localdate()

    incomplete_attendance_count = 0

    teaching_assignments = TeachingAssignment.objects.filter(
        teacher__user=request.user,
        academic_year__is_active=True,
    ).select_related(
        "section",
        "subject",
    )

    for assignment in teaching_assignments:
        student_count = Student.objects.filter(
            section=assignment.section
        ).count()

        if student_count == 0:
            continue

        attendance_count = Attendance.objects.filter(
            teaching_assignment=assignment,
            attendance_date=today,
        ).values("student").distinct().count()

        if attendance_count < student_count:
            incomplete_attendance_count += 1
    ungraded_quizzes_count = 0

    quizzes = Assessment.objects.filter(
        teaching_assignment__teacher__user=request.user,
        teaching_assignment__academic_year__is_active=True,
        assessment_type="quiz",
    ).select_related(
        "teaching_assignment__section",
    )

    for quiz in quizzes:
        student_count = Student.objects.filter(
            section=quiz.teaching_assignment.section
        ).count()

        if student_count == 0:
            continue

        graded_student_count = Grade.objects.filter(
            assessment=quiz
        ).values("student").distinct().count()

        if graded_student_count < student_count:
            ungraded_quizzes_count += 1
    for quiz in quizzes:
        ...
        if graded_student_count < student_count:
            ungraded_quizzes_count += 1

    lesson_plans_due_count = LessonPlan.objects.filter(
        teaching_assignment__teacher__user=request.user,
        teaching_assignment__academic_year__is_active=True,
        planned_date__lte=today,
    ).exclude(
        status="completed"
    ).count()
    recent_activity = []

    recent_lesson_plans = LessonPlan.objects.filter(
        teaching_assignment__teacher__user=request.user,
        teaching_assignment__academic_year__is_active=True,
    ).select_related(
        "teaching_assignment__subject",
    ).order_by("-last_updated")[:5]

    for lesson_plan in recent_lesson_plans:
        recent_activity.append({
            "type": "Lesson plan",
            "title": lesson_plan.title,
            "detail": lesson_plan.teaching_assignment.subject.subject_name,
            "date": lesson_plan.last_updated,
            "icon": "✓",
            "icon_class": "green-bg",
        })

    recent_assessments = Assessment.objects.filter(
        teaching_assignment__teacher__user=request.user,
        teaching_assignment__academic_year__is_active=True,
    ).select_related(
        "teaching_assignment__subject",
    ).order_by("-date_created")[:5]

    for assessment in recent_assessments:
        recent_activity.append({
            "type": "Assessment",
            "title": assessment.title,
            "detail": assessment.teaching_assignment.subject.subject_name,
            "date": assessment.date_created,
            "icon": "◆",
            "icon_class": "peach-bg",
        })

    recent_grades = Grade.objects.filter(
        assessment__teaching_assignment__teacher__user=request.user,
        assessment__teaching_assignment__academic_year__is_active=True,
    ).select_related(
        "assessment",
        "student",
    ).order_by("-last_updated")[:5]

    for grade in recent_grades:
        recent_activity.append({
            "type": "Grade recorded",
            "title": grade.assessment.title,
            "detail": str(grade.student),
            "date": grade.last_updated,
            "icon": "✓",
            "icon_class": "blue-bg",
        })

    recent_attendance = Attendance.objects.filter(
        teaching_assignment__teacher__user=request.user,
        teaching_assignment__academic_year__is_active=True,
    ).select_related(
        "teaching_assignment__subject",
        "student",
    ).order_by("-date_recorded")[:5]

    for attendance in recent_attendance:
        recent_activity.append({
            "type": "Attendance recorded",
            "title": attendance.teaching_assignment.subject.subject_name,
            "detail": str(attendance.student),
            "date": attendance.date_recorded,
            "icon": "✓",
            "icon_class": "green-bg",
        })

    recent_activity.sort(
        key=lambda activity: activity["date"],
        reverse=True,
    )

    recent_activity = recent_activity[:5]

    reminders = []

    if lesson_plans_due_count > 0:
        reminders.append({
            "title": "Lesson plans due",
            "detail": f"{lesson_plans_due_count} lesson plan(s) need attention.",
            "icon": "!",
            "icon_class": "amber-mark",
        })

    if ungraded_quizzes_count > 0:
        reminders.append({
            "title": "Quizzes need grading",
            "detail": f"{ungraded_quizzes_count} quiz(es) need grading.",
            "icon": "!",
            "icon_class": "amber-mark",
        })

    if incomplete_attendance_count > 0:
        reminders.append({
            "title": "Attendance incomplete",
            "detail": (
                f"{incomplete_attendance_count} section(s) need "
                "today's attendance."
            ),
            "icon": "!",
            "icon_class": "teal-mark",
        })
        
    context = {
        "recent_activity": recent_activity,
        "reminders": reminders,
    }
    context = {
        "total_students": total_students,
        "total_teachers": total_teachers,
        "total_subjects": total_subjects,
        "my_subjects": my_subjects,
        "incomplete_attendance_count": incomplete_attendance_count,
        "ungraded_quizzes_count": ungraded_quizzes_count,
        "lesson_plans_due_count": lesson_plans_due_count,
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

def register(request):

    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":

        role = request.POST.get("role", "").strip().lower()
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")

        if role not in ["teacher", "student"]:
            messages.error(request, "Please select Teacher or Student.")
            return render(request, "register.html")

        if not username or not email or not password or not confirm_password:
            messages.error(request, "Please complete all required fields.")
            return render(request, "register.html")

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")
            return render(request, "register.html")

        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return render(request, "register.html")

        new_user = User(
            username=username,
            email=email,
        )

        if len(password) < 6:
            messages.error(request, "Password must be at least 6 characters.")
            return render(request, "register.html")

        if role == "teacher":

            first_name = request.POST.get("first_name", "").strip()
            last_name = request.POST.get("last_name", "").strip()
            employee_id = request.POST.get("employee_id", "").strip()

            if not first_name or not last_name or not employee_id:
                messages.error(request, "Please complete your teacher information.")
                return render(request, "register.html")

            if TeacherProfile.objects.filter(employee_id=employee_id).exists():
                messages.error(request, "Employee ID already exists.")
                return render(request, "register.html")

            try:
                with transaction.atomic():

                    user = User.objects.create_user(
                        username=username,
                        email=email,
                        password=password,
                        first_name=first_name,
                        last_name=last_name,
                    )

                    TeacherProfile.objects.create(
                        user=user,
                        employee_id=employee_id,
                        first_name=first_name,
                        last_name=last_name,
                    )

                login(request, user)
                return redirect("dashboard")

            except Exception:
                messages.error(
                    request,
                    "Unable to create the teacher account. Please try again."
                )
                return render(request, "register.html")

        elif role == "student":

            student_id = request.POST.get("student_id", "").strip()

            if not student_id:
                messages.error(request, "Please enter your Student ID.")
                return render(request, "register.html")

            student = Student.objects.filter(
                student_id=student_id
            ).first()

            if student is None:
                messages.error(request, "Student ID does not exist.")
                return render(request, "register.html")

            if student.user_id is not None:
                messages.error(request, "This student already has an account.")
                return render(request, "register.html")

            try:
                with transaction.atomic():

                    user = User.objects.create_user(
                        username=username,
                        email=email,
                        password=password,
                        first_name=student.first_name,
                        last_name=student.last_name,
                    )

                    student.user = user
                    student.save(update_fields=["user"])

                login(request, user)
                return redirect("dashboard")

            except Exception:
                messages.error(
                    request,
                    "Unable to create the student account. Please try again."
                )
                return render(request, "register.html")

    return render(request, "register.html")