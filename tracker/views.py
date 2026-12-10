from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.contrib.auth.models import User
from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from django.db.models.deletion import ProtectedError

from .forms import StudentForm, SubjectForm, TeachingAssignmentForm

from .models import (
    TeacherProfile,
    Student,
    Subject,
    Section,
    AcademicYear,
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
        "total_students": total_students,
        "total_teachers": total_teachers,
        "total_subjects": total_subjects,
        "my_subjects": my_subjects,
        "incomplete_attendance_count": incomplete_attendance_count,
        "ungraded_quizzes_count": ungraded_quizzes_count,
        "lesson_plans_due_count": lesson_plans_due_count,
        "recent_activity": recent_activity,
        "reminders": reminders,
    }

    return render(request, "dashboard.html", context)

def _is_admin_user(user):
    return (
        user.is_superuser
        or user.is_staff
        or user.groups.filter(name="Administrator").exists()
    )


def _subjects_page_context(request, subject_form=None, assignment_form=None, editing_subject=None):
    is_admin = _is_admin_user(request.user)

    if is_admin:
        subject_list = Subject.objects.all()
        assignments = TeachingAssignment.objects.all()
    elif hasattr(request.user, "teacher_profile"):
        assignments = TeachingAssignment.objects.filter(
            teacher__user=request.user
        )
        subject_list = Subject.objects.filter(
            teaching_assignments__teacher__user=request.user
        ).distinct()
    else:
        raise PermissionDenied

    assignments = assignments.select_related(
        "teacher__user", "subject", "section", "academic_year"
    ).order_by("-academic_year__start_date", "subject__subject_code", "section__section_name")
    subject_list = subject_list.prefetch_related("teaching_assignments").order_by("subject_code")

    return {
        "subjects": subject_list,
        "assignments": assignments,
        "can_manage": is_admin,
        "subject_form": subject_form or SubjectForm(),
        "assignment_form": assignment_form or TeachingAssignmentForm(),
        "editing_subject": editing_subject,
        "active_academic_years": AcademicYear.objects.filter(is_active=True).count(),
    }


@login_required
def subjects(request):
    is_admin = _is_admin_user(request.user)

    if request.method == "POST":
        if not is_admin:
            raise PermissionDenied

        action = request.POST.get("action", "create_subject")
        if action == "create_assignment":
            assignment_form = TeachingAssignmentForm(request.POST)
            subject_form = SubjectForm()
            if assignment_form.is_valid():
                assignment_form.save()
                messages.success(request, "Teaching assignment created successfully.")
                return redirect("subjects")
            context = _subjects_page_context(request, subject_form, assignment_form)
            context["open_assignment_modal"] = True
            return render(request, "subjects.html", context)

        subject_form = SubjectForm(request.POST)
        assignment_form = TeachingAssignmentForm()
        if subject_form.is_valid():
            subject_form.save()
            messages.success(request, "Subject created successfully.")
            return redirect("subjects")
        context = _subjects_page_context(request, subject_form, assignment_form)
        context["open_subject_modal"] = True
        return render(request, "subjects.html", context)

    return render(request, "subjects.html", _subjects_page_context(request))


@login_required
def subject_edit(request, pk):
    if not _is_admin_user(request.user):
        raise PermissionDenied

    subject = get_object_or_404(Subject, pk=pk)
    if request.method == "POST":
        form = SubjectForm(request.POST, instance=subject)
        if form.is_valid():
            form.save()
            messages.success(request, "Subject updated successfully.")
            return redirect("subjects")
    else:
        form = SubjectForm(instance=subject)

    context = _subjects_page_context(request, subject_form=form, editing_subject=subject)
    context["open_subject_modal"] = True
    return render(request, "subjects.html", context)


@login_required
def subject_delete(request, pk):
    if request.method != "POST":
        raise PermissionDenied
    if not _is_admin_user(request.user):
        raise PermissionDenied

    subject = get_object_or_404(Subject, pk=pk)
    try:
        subject.delete()
        messages.success(request, "Subject deleted successfully.")
    except ProtectedError:
        messages.error(request, "This subject cannot be deleted because it is used by existing teaching assignments.")
    return redirect("subjects")


@login_required
def teaching_assignment_delete(request, pk):
    if request.method != "POST":
        raise PermissionDenied
    if not _is_admin_user(request.user):
        raise PermissionDenied

    assignment = get_object_or_404(TeachingAssignment, pk=pk)
    try:
        assignment.delete()
        messages.success(request, "Teaching assignment deleted successfully.")
    except ProtectedError:
        messages.error(request, "This assignment cannot be deleted because it already has lesson plans, assessments, grades, or attendance records.")
    return redirect("subjects")


@login_required
def lesson_plans(request):
    return render(request, "lesson_plans.html")




@login_required
def students(request):
    is_admin = (
    request.user.is_superuser
    or request.user.is_staff
    or request.user.groups.filter(name="Administrator").exists()
)

    if is_admin:
        student_records = Student.objects.all()
        sections = Section.objects.all()

    elif hasattr(request.user, "teacher_profile"):
        assigned_sections = Section.objects.filter(
            teaching_assignments__teacher__user=request.user,
            teaching_assignments__academic_year__is_active=True,
        ).distinct()

        student_records = Student.objects.filter(
            section__in=assigned_sections
        )

        sections = assigned_sections

    else:
        raise PermissionDenied

    all_student_records = student_records

    search_query = request.GET.get("q", "").strip()

    if search_query:
        student_records = student_records.filter(
            Q(student_id__icontains=search_query)
            | Q(first_name__icontains=search_query)
            | Q(middle_name__icontains=search_query)
            | Q(last_name__icontains=search_query)
        )

    selected_section = request.GET.get("section", "")

    if selected_section:
        student_records = student_records.filter(
            section_id=selected_section
        )

    student_records = student_records.select_related(
        "section",
        "user",
    ).order_by("last_name", "first_name")

    form = StudentForm()

    if request.method == "POST":

        if not is_admin:
            raise PermissionDenied

        form = StudentForm(request.POST)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Student record added successfully."
            )

            return redirect("students")

    total_students = all_student_records.count()

    registered_students = all_student_records.filter(
        user__isnull=False
    ).count()

    pending_students = total_students - registered_students

    total_sections = sections.count()

    context = {
        "students": student_records,
        "sections": sections,
        "form": form,
        "can_add": is_admin,
        "search_query": search_query,
        "selected_section": selected_section,
        "total_students": total_students,
        "registered_students": registered_students,
        "pending_students": pending_students,
        "total_sections": total_sections,
    }

    return render(request, "students.html", context)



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