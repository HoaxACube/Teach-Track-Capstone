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
from django.core.exceptions import ValidationError
from decimal import Decimal, InvalidOperation
from django.contrib.auth import update_session_auth_hash

from .forms import (
    StudentForm,
    SubjectForm,
    TeachingAssignmentForm,
    LessonPlanForm,
    AssessmentForm,
    AttendanceSessionForm,
    AccountSettingsForm,
    PasswordSettingsForm,
    SectionForm,
)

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

    section_form = SectionForm()
    open_section_modal = False

    if request.method == "POST":
        if not _is_admin_user(request.user):
            raise PermissionDenied

        action = request.POST.get("action")

        if action == "create_section":
            section_form = SectionForm(request.POST)
            if section_form.is_valid():
                section_form.save()
                messages.success(request, "Section created successfully.")
                return redirect("dashboard")
            open_section_modal = True

        elif action == "remove_section":
            section_id = request.POST.get("section_id")
            section = get_object_or_404(Section, pk=section_id)
            try:
                section.delete()
                messages.success(request, "Section removed successfully.")
            except ProtectedError:
                messages.error(
                    request,
                    "This section cannot be removed because it is assigned to students or teaching assignments. Reassign those records first."
                )
            return redirect("dashboard")

        else:
            raise PermissionDenied

    total_students = Student.objects.count()
    total_teachers = TeacherProfile.objects.count()
    total_subjects = Subject.objects.count()

    if _is_admin_user(request.user):
        today_classes = TeachingAssignment.objects.filter(
            academic_year__is_active=True
        )
    elif hasattr(request.user, "teacher_profile"):
        today_classes = TeachingAssignment.objects.filter(
            teacher__user=request.user,
            academic_year__is_active=True,
        )
    else:
        today_classes = TeachingAssignment.objects.none()

    today_classes = today_classes.select_related(
        "subject",
        "section",
        "teacher",
        "academic_year",
    ).order_by(
        "subject__subject_name",
        "section__section_name",
    )

    my_subjects = Subject.objects.filter(
        teaching_assignments__teacher__user=request.user
    ).distinct()

    today = timezone.localdate()

    if not _is_admin_user(request.user) and hasattr(request.user, "student_profile"):
        student = request.user.student_profile
        assignments = TeachingAssignment.objects.filter(
            section=student.section
        ).select_related("subject", "section", "academic_year").order_by(
            "subject__subject_code"
        )
        grades = Grade.objects.filter(student=student).select_related(
            "assessment", "assessment__teaching_assignment__subject"
        ).order_by("-assessment__assessment_date")
        grade_percentages = [
            (grade.score / grade.assessment.total_points) * 100
            for grade in grades
            if grade.assessment.total_points
        ]
        average_percentage = (
            round(sum(grade_percentages) / len(grade_percentages), 2)
            if grade_percentages else 0
        )
        attendance_records = Attendance.objects.filter(student=student)
        attendance_counts = {
            status: attendance_records.filter(status=status).count()
            for status, label in Attendance.STATUS_CHOICES
        }
        counted_attendance = (
            attendance_counts["present"]
            + attendance_counts["absent"]
            + attendance_counts["late"]
        )
        attendance_percentage = (
            round(
                (attendance_counts["present"] + attendance_counts["late"])
                / counted_attendance * 100, 2
            ) if counted_attendance else 0
        )
        return render(request, "student_dashboard.html", {
            "student": student,
            "assignments": assignments,
            "subject_count": assignments.values("subject_id").distinct().count(),
            "grade_count": grades.count(),
            "average_percentage": average_percentage,
            "attendance_counts": attendance_counts,
            "attendance_total": attendance_records.count(),
            "attendance_percentage": attendance_percentage,
            "recent_grades": grades[:5],
        })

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
        
    if _is_admin_user(request.user):
        account_role = "Administrator"
    elif hasattr(request.user, "teacher_profile"):
        account_role = "Teacher"
    elif hasattr(request.user, "student_profile"):
        account_role = "Student"
    else:
        account_role = "Unassigned"

    lesson_form = None
    assessment_form = None
    has_teaching_assignments = False

    if account_role == "Teacher":

        lesson_assignments = _lesson_plan_assignments_for_user(request.user)
        assessment_assignments = _assessment_assignments_for_user(request.user)

        lesson_form = LessonPlanForm()
        lesson_form.fields["teaching_assignment"].queryset = lesson_assignments

        assessment_form = AssessmentForm()
        assessment_form.fields["teaching_assignment"].queryset = assessment_assignments

        has_teaching_assignments = lesson_assignments.exists()

    context = {
        "total_students": total_students,
        "total_teachers": total_teachers,
        "total_subjects": total_subjects,
        "today_classes": today_classes,
        "my_subjects": my_subjects,
        "incomplete_attendance_count": incomplete_attendance_count,
        "ungraded_quizzes_count": ungraded_quizzes_count,
        "lesson_plans_due_count": lesson_plans_due_count,
        "recent_activity": recent_activity,
        "reminders": reminders,
        "account_role": account_role,
        "section_form": section_form,
        "sections_for_removal": Section.objects.order_by("section_name"),
        "open_section_modal": open_section_modal,
        "lesson_form": lesson_form,
        "assessment_form": assessment_form,
        "has_teaching_assignments": has_teaching_assignments,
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
    elif hasattr(request.user, "student_profile"):
        student = request.user.student_profile
        assignments = TeachingAssignment.objects.filter(section=student.section)
        subject_list = Subject.objects.filter(
            teaching_assignments__section=student.section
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
        "is_student": hasattr(request.user, "student_profile"),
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








def _lesson_plan_assignments_for_user(user):
    if _is_admin_user(user):
        assignments = TeachingAssignment.objects.all()
    elif hasattr(user, "teacher_profile"):
        assignments = TeachingAssignment.objects.filter(
            teacher__user=user
        )
    else:
        raise PermissionDenied

    return assignments.select_related(
        "teacher__user",
        "subject",
        "section",
        "academic_year",
    ).order_by(
        "-academic_year__start_date",
        "subject__subject_code",
        "section__section_name",
    )


def _lesson_plan_queryset_for_user(user):
    assignments = _lesson_plan_assignments_for_user(user)
    return LessonPlan.objects.filter(
        teaching_assignment__in=assignments
    ).select_related(
        "teaching_assignment__teacher__user",
        "teaching_assignment__subject",
        "teaching_assignment__section",
        "teaching_assignment__academic_year",
    )


def _lesson_plan_page_context(request, form=None, editing_lesson_plan=None):
    assignments = _lesson_plan_assignments_for_user(request.user)
    lesson_plans = _lesson_plan_queryset_for_user(request.user).order_by(
        "planned_date",
        "title",
    )

    lesson_form = form or LessonPlanForm()
    lesson_form.fields["teaching_assignment"].queryset = assignments

    return {
        "lesson_plans": lesson_plans,
        "lesson_form": lesson_form,
        "editing_lesson_plan": editing_lesson_plan,
        "can_manage_lesson_plans": _is_admin_user(request.user),
        "has_teaching_assignments": assignments.exists(),
    }


@login_required
def lesson_plans(request):
    assignments = _lesson_plan_assignments_for_user(request.user)

    if request.method == "POST":
        form = LessonPlanForm(request.POST)
        form.fields["teaching_assignment"].queryset = assignments

        if form.is_valid():
            form.save()
            messages.success(request, "Lesson plan created successfully.")
            return redirect("lesson_plans")

        context = _lesson_plan_page_context(request, form=form)
        context["open_lesson_modal"] = True
        return render(request, "lesson_plans.html", context)

    return render(
        request,
        "lesson_plans.html",
        _lesson_plan_page_context(request),
    )


@login_required
def lesson_plan_edit(request, pk):
    lesson_plan = get_object_or_404(
        _lesson_plan_queryset_for_user(request.user),
        pk=pk,
    )
    assignments = _lesson_plan_assignments_for_user(request.user)

    if request.method == "POST":
        form = LessonPlanForm(request.POST, instance=lesson_plan)
        form.fields["teaching_assignment"].queryset = assignments

        if form.is_valid():
            form.save()
            messages.success(request, "Lesson plan updated successfully.")
            return redirect("lesson_plans")
    else:
        form = LessonPlanForm(instance=lesson_plan)
        form.fields["teaching_assignment"].queryset = assignments

    context = _lesson_plan_page_context(
        request,
        form=form,
        editing_lesson_plan=lesson_plan,
    )
    context["open_lesson_modal"] = True
    return render(request, "lesson_plans.html", context)


@login_required
def lesson_plan_delete(request, pk):
    if request.method != "POST":
        raise PermissionDenied

    lesson_plan = get_object_or_404(
        _lesson_plan_queryset_for_user(request.user),
        pk=pk,
    )
    lesson_plan.delete()
    messages.success(request, "Lesson plan deleted successfully.")
    return redirect("lesson_plans")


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




def _assessment_assignments_for_user(user):
    if _is_admin_user(user):
        assignments = TeachingAssignment.objects.all()
    elif hasattr(user, "teacher_profile"):
        assignments = TeachingAssignment.objects.filter(teacher__user=user)
    else:
        raise PermissionDenied

    return assignments.select_related(
        "teacher__user", "subject", "section", "academic_year"
    ).order_by(
        "-academic_year__start_date", "subject__subject_code", "section__section_name"
    )


def _assessment_queryset_for_user(user):
    return Assessment.objects.filter(
        teaching_assignment__in=_assessment_assignments_for_user(user)
    ).select_related(
        "teaching_assignment__teacher__user",
        "teaching_assignment__subject",
        "teaching_assignment__section",
        "teaching_assignment__academic_year",
    )


def _grades_page_context(user, form=None, editing_assessment=None):
    assignments = _assessment_assignments_for_user(user)

    assessments = _assessment_queryset_for_user(user).order_by(
        "-assessment_date", "-date_created"
    )

    assessment_form = form or AssessmentForm()
    assessment_form.fields["teaching_assignment"].queryset = assignments

    total_graded = 0
    total_pending = 0

    for assessment in assessments:
        section_students = Student.objects.filter(
            section=assessment.teaching_assignment.section
        )
        graded_count = Grade.objects.filter(assessment=assessment).count()
        total_graded += graded_count
        total_pending += max(section_students.count() - graded_count, 0)

    return {
        "assessments": assessments,
        "assessment_form": assessment_form,
        "editing_assessment": editing_assessment,
        "can_manage_assessments": True,
        "total_assessments": assessments.count(),
        "total_subjects": assessments.values(
            "teaching_assignment__subject_id"
        ).distinct().count(),
        "graded_students": total_graded,
        "pending_grades": total_pending,
        "has_teaching_assignments": assignments.exists(),
    }


@login_required
def grades(request):
    if not _is_admin_user(request.user) and hasattr(request.user, "student_profile"):
        student = request.user.student_profile
        student_grades = Grade.objects.filter(student=student).select_related(
            "assessment",
            "assessment__teaching_assignment__subject",
            "assessment__teaching_assignment__section",
        ).order_by("-assessment__assessment_date", "-date_recorded")
        grade_rows = []
        for grade in student_grades:
            percentage = (
                round((grade.score / grade.assessment.total_points) * 100, 2)
                if grade.assessment.total_points else 0
            )
            grade_rows.append({"grade": grade, "percentage": percentage})
        return render(request, "student_grades.html", {
            "student": student,
            "grade_rows": grade_rows,
            "total_grades": len(grade_rows),
        })

    assignments = _assessment_assignments_for_user(request.user)

    if request.method == "POST":
        form = AssessmentForm(request.POST)
        form.fields["teaching_assignment"].queryset = assignments

        if form.is_valid():
            form.save()
            messages.success(request, "Assessment created successfully.")
            return redirect("grades")

        context = _grades_page_context(request.user, form=form)
        context["open_assessment_modal"] = True
        return render(request, "grades.html", context)

    return render(request, "grades.html", _grades_page_context(request.user))


@login_required
def assessment_edit(request, pk):
    assessment = get_object_or_404(
        _assessment_queryset_for_user(request.user),
        pk=pk,
    )
    assignments = _assessment_assignments_for_user(request.user)

    if request.method == "POST":
        form = AssessmentForm(request.POST, instance=assessment)
        form.fields["teaching_assignment"].queryset = assignments
        if form.is_valid():
            form.save()
            messages.success(request, "Assessment updated successfully.")
            return redirect("grades")
    else:
        form = AssessmentForm(instance=assessment)
        form.fields["teaching_assignment"].queryset = assignments

    context = _grades_page_context(
        request.user,
        form=form,
        editing_assessment=assessment,
    )
    context["open_assessment_modal"] = True
    return render(request, "grades.html", context)


@login_required
def assessment_delete(request, pk):
    if request.method != "POST":
        raise PermissionDenied

    assessment = get_object_or_404(
        _assessment_queryset_for_user(request.user),
        pk=pk,
    )
    try:
        assessment.delete()
        messages.success(request, "Assessment deleted successfully.")
    except ProtectedError:
        messages.error(
            request,
            "This assessment cannot be deleted because grades have already been recorded."
        )
    return redirect("grades")


@login_required
def assessment_gradebook(request, pk):
    assessment = get_object_or_404(
        _assessment_queryset_for_user(request.user),
        pk=pk,
    )
    students = Student.objects.filter(
        section=assessment.teaching_assignment.section
    ).select_related("section").order_by("last_name", "first_name")

    existing_grades = {
        grade.student_id: grade
        for grade in Grade.objects.filter(assessment=assessment)
    }

    if request.method == "POST":
        valid_entries = []
        errors = []

        for student in students:
            raw_score = request.POST.get(f"score_{student.pk}", "").strip()
            remarks = request.POST.get(f"remarks_{student.pk}", "").strip()

            if raw_score == "":
                continue

            try:
                score = Decimal(raw_score)
            except (InvalidOperation, TypeError):
                errors.append(f"Enter a valid score for {student.first_name} {student.last_name}.")
                continue

            if score < 0:
                errors.append(f"Score for {student.first_name} {student.last_name} cannot be negative.")
                continue

            if score > assessment.total_points:
                errors.append(
                    f"Score for {student.first_name} {student.last_name} "
                    f"cannot exceed {assessment.total_points}."
                )
                continue

            valid_entries.append((student, score, remarks))

        if errors:
            for error in errors:
                messages.error(request, error)
        elif not valid_entries:
            messages.warning(request, "Enter at least one score before saving.")
        else:
            try:
                with transaction.atomic():
                    for student, score, remarks in valid_entries:
                        grade = existing_grades.get(student.pk)
                        if grade is None:
                            grade = Grade(
                                assessment=assessment,
                                student=student,
                                score=score,
                                remarks=remarks,
                            )
                        else:
                            grade.score = score
                            grade.remarks = remarks

                        grade.full_clean()
                        grade.save()

                messages.success(request, "Grades saved successfully.")
                return redirect("assessment_gradebook", pk=assessment.pk)
            except ValidationError as error:
                messages.error(request, f"Unable to save grades: {error}")

    grade_rows = []
    percentages = []

    for student in students:
        grade = existing_grades.get(student.pk)
        percentage = None
        if grade is not None:
            percentage = (grade.score / assessment.total_points) * Decimal("100")
            percentages.append(percentage)

        grade_rows.append({
            "student": student,
            "grade": grade,
            "percentage": percentage,
        })

    average_percentage = (
        sum(percentages) / len(percentages)
        if percentages else None
    )

    context = {
        "assessment": assessment,
        "grade_rows": grade_rows,
        "total_students": students.count(),
        "graded_count": len(percentages),
        "pending_count": students.count() - len(percentages),
        "average_percentage": average_percentage,
        "highest_percentage": max(percentages) if percentages else None,
        "lowest_percentage": min(percentages) if percentages else None,
    }
    return render(request, "gradebook.html", context)





def _attendance_assignments_for_user(user):
    if _is_admin_user(user):
        assignments = TeachingAssignment.objects.all()
    elif hasattr(user, "teacher_profile"):
        assignments = TeachingAssignment.objects.filter(
            teacher__user=user
        )
    else:
        raise PermissionDenied

    return assignments.select_related(
        "teacher__user",
        "subject",
        "section",
        "academic_year",
    ).order_by(
        "-academic_year__start_date",
        "subject__subject_code",
        "section__section_name",
    )


@login_required
def attendance(request):
    from django.utils import timezone

    if not _is_admin_user(request.user) and hasattr(request.user, "student_profile"):
        student = request.user.student_profile
        records = Attendance.objects.filter(student=student).select_related(
            "teaching_assignment__subject",
            "teaching_assignment__section",
            "teaching_assignment__academic_year",
        ).order_by("-attendance_date", "-date_recorded")
        counts = {
            status: records.filter(status=status).count()
            for status, label in Attendance.STATUS_CHOICES
        }
        counted = counts["present"] + counts["absent"] + counts["late"]
        attendance_percentage = (
            round((counts["present"] + counts["late"]) / counted * 100, 2)
            if counted else 0
        )
        return render(request, "student_attendance.html", {
            "student": student,
            "attendance_records": records,
            "total_records": records.count(),
            "counts": counts,
            "attendance_percentage": attendance_percentage,
        })

    assignments = _attendance_assignments_for_user(request.user)

    selected_assignment = None
    selected_date = timezone.localdate()

    if request.method == "POST":
        session_form = AttendanceSessionForm(
            request.POST,
            assignments=assignments,
        )

        if session_form.is_valid():
            selected_assignment = session_form.cleaned_data[
                "teaching_assignment"
            ]
            selected_date = session_form.cleaned_data["attendance_date"]

            students = Student.objects.filter(
                section=selected_assignment.section
            ).order_by("last_name", "first_name")

            try:
                with transaction.atomic():
                    for student in students:
                        status = request.POST.get(
                            f"status_{student.pk}", ""
                        )
                        remarks = request.POST.get(
                            f"remarks_{student.pk}", ""
                        ).strip()

                        valid_statuses = dict(Attendance.STATUS_CHOICES)

                        if status not in valid_statuses:
                            raise ValidationError(
                                f"Please select a valid attendance status "
                                f"for {student.first_name} {student.last_name}."
                            )

                        record, created = Attendance.objects.get_or_create(
                            student=student,
                            teaching_assignment=selected_assignment,
                            attendance_date=selected_date,
                            defaults={
                                "status": status,
                                "remarks": remarks,
                            },
                        )

                        if not created:
                            record.status = status
                            record.remarks = remarks

                        record.full_clean()
                        record.save()

                messages.success(
                    request,
                    "Attendance saved successfully."
                )
                return redirect(
                    f"{request.path}?teaching_assignment={selected_assignment.pk}"
                    f"&date={selected_date.isoformat()}"
                )

            except ValidationError as error:
                messages.error(request, str(error))
            except Exception:
                messages.error(
                    request,
                    "Unable to save attendance. Please try again."
                )

        else:
            messages.error(
                request,
                "Please select a valid teaching assignment and date."
            )

    else:
        assignment_id = request.GET.get("teaching_assignment")
        date_value = request.GET.get("date")

        if date_value:
            from datetime import date

            try:
                selected_date = date.fromisoformat(date_value)
            except ValueError:
                selected_date = timezone.localdate()

        if assignment_id:
            selected_assignment = assignments.filter(
                pk=assignment_id
            ).first()

        session_form = AttendanceSessionForm(
            assignments=assignments,
            initial={
                "teaching_assignment": selected_assignment,
                "attendance_date": selected_date,
            },
        )

    students = Student.objects.none()
    existing_attendance = {}
    attendance_records = Attendance.objects.filter(
        teaching_assignment__in=assignments
    ).select_related(
        "student",
        "teaching_assignment__subject",
        "teaching_assignment__section",
        "teaching_assignment__teacher",
    ).order_by(
        "-attendance_date",
        "student__last_name",
    )[:100]

    statistics = {
        "total_students": 0,
        "present": 0,
        "absent": 0,
        "late": 0,
        "excused": 0,
        "attendance_percentage": 0,
    }

    if selected_assignment:
        students = Student.objects.filter(
            section=selected_assignment.section
        ).order_by("last_name", "first_name")

        records = Attendance.objects.filter(
            teaching_assignment=selected_assignment,
            attendance_date=selected_date,
        ).select_related("student")

        existing_attendance = {
            record.student_id: record
            for record in records
        }

        statistics["total_students"] = students.count()

        for record in records:
            statistics[record.status] += 1

        counted = (
            statistics["present"]
            + statistics["absent"]
            + statistics["late"]
        )

        if counted:
            statistics["attendance_percentage"] = round(
                (
                    statistics["present"]
                    + statistics["late"]
                ) / counted * 100,
                2,
            )
    student_rows = []

    if selected_assignment:
        for student in students:
            student_rows.append({
                "student": student,
                "attendance": existing_attendance.get(student.pk),
            })
            
    return render(
        request,
        "attendance.html",
        {
            "session_form": session_form,
            "assignments": assignments,
            "selected_assignment": selected_assignment,
            "selected_date": selected_date,
            "students": students,
            "student_rows": student_rows,
            "existing_attendance": existing_attendance,
            "attendance_records": attendance_records,
            "statistics": statistics,
            "has_teaching_assignments": assignments.exists(),
            "can_manage_attendance": (
                _is_admin_user(request.user)
                or hasattr(request.user, "teacher_profile")
            ),
        },
    )


@login_required
def settings(request):
    user = request.user

    if _is_admin_user(user):
        account_role = "Administrator"
        profile = None
    elif hasattr(user, "teacher_profile"):
        account_role = "Teacher"
        profile = user.teacher_profile
    elif hasattr(user, "student_profile"):
        account_role = "Student"
        profile = user.student_profile
    else:
        account_role = "Unassigned"
        profile = None

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "change_password":
            password_form = PasswordSettingsForm(
                user,
                request.POST
            )
            account_form = AccountSettingsForm(instance=user)

            if password_form.is_valid():
                new_password = password_form.cleaned_data["new_password"]

                user.set_password(new_password)
                user.save()

                update_session_auth_hash(request, user)

                messages.success(
                    request,
                    "Your password has been changed successfully."
                )
                return redirect("settings")

        else:
            account_form = AccountSettingsForm(
                request.POST,
                instance=user
            )
            password_form = PasswordSettingsForm(user)

            if account_form.is_valid():
                with transaction.atomic():
                    updated_user = account_form.save()

                    if account_role == "Teacher" and profile:
                        profile.first_name = updated_user.first_name
                        profile.last_name = updated_user.last_name
                        profile.save()

                    elif account_role == "Student" and profile:
                        profile.first_name = updated_user.first_name
                        profile.last_name = updated_user.last_name
                        profile.email = updated_user.email
                        profile.save()

                messages.success(
                    request,
                    "Your account information has been updated successfully."
                )
                return redirect("settings")

    else:
        account_form = AccountSettingsForm(instance=user)
        password_form = PasswordSettingsForm(user)

    context = {
        "account_form": account_form,
        "password_form": password_form,
        "account_role": account_role,
        "profile": profile,
    }

    return render(request, "settings.html", context)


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