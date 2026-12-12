
from django.contrib import admin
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

@admin.register(TeacherProfile)
class TeacherProfileAdmin(admin.ModelAdmin):
    list_display = (
        "employee_id",
        "first_name",
        "last_name",
        "user",
    )
    search_fields = (
        "employee_id",
        "first_name",
        "last_name",
    )

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = (
        "student_id",
        "first_name",
        "last_name",
        "section",
        "user",
    )
    search_fields = (
        "student_id",
        "first_name",
        "last_name",
    )
    list_filter = ("section", "gender")


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = (
        "subject_code",
        "subject_name",
    )
    search_fields = (
        "subject_code",
        "subject_name",
    )


@admin.register(Section)
class SectionAdmin(admin.ModelAdmin):
    list_display = (
        "course",
        "grade_level",
        "section_name",
    )
    search_fields = (
        "course",
        "grade_level",
        "section_name",
    )
    list_filter = (
        "course",
        "grade_level",
    )

@admin.register(AcademicYear)
class AcademicYearAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "start_date",
        "end_date",
        "is_active",
    )
    list_filter = ("is_active",)
    search_fields = ("name",)

@admin.register(TeachingAssignment)
class TeachingAssignmentAdmin(admin.ModelAdmin):
    list_display = (
        "teacher",
        "subject",
        "section",
        "academic_year",
    )
    list_filter = (
        "subject",
        "section",
        "academic_year",
    )
    search_fields = (
        "teacher__first_name",
        "teacher__last_name",
        "subject__subject_name",
        "section__section_name",
    )

@admin.register(LessonPlan)
class LessonPlanAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "teaching_assignment",
        "planned_date",
        "status",
    )
    list_filter = (
        "status",
        "planned_date",
    )
    search_fields = (
        "title",
        "teaching_assignment__teacher__first_name",
        "teaching_assignment__teacher__last_name",
        "teaching_assignment__subject__subject_name",
        "teaching_assignment__section__section_name",
    )


@admin.register(Assessment)
class AssessmentAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "teaching_assignment",
        "assessment_type",
        "assessment_date",
        "total_points",
    )
    list_filter = (
        "assessment_type",
        "assessment_date",
    )
    search_fields = (
        "title",
        "teaching_assignment__teacher__first_name",
        "teaching_assignment__teacher__last_name",
        "teaching_assignment__subject__subject_name",
        "teaching_assignment__section__section_name",
    )


@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "assessment",
        "score",
        "date_recorded",
    )
    list_filter = (
        "assessment",
        "date_recorded",
    )
    search_fields = (
        "student__student_id",
        "student__first_name",
        "student__last_name",
        "assessment__title",
    )

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "teaching_assignment",
        "attendance_date",
        "status",
    )
    list_filter = (
        "status",
        "attendance_date",
    )
    search_fields = (
        "student__student_id",
        "student__first_name",
        "student__last_name",
        "teaching_assignment__teacher__first_name",
        "teaching_assignment__teacher__last_name",
        "teaching_assignment__subject__subject_name",
        "teaching_assignment__section__section_name",
    )
