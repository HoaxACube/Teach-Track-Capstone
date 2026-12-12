
from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator


class TeacherProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="teacher_profile"
    )
    employee_id = models.CharField(max_length=30, unique=True)
    first_name = models.CharField(max_length=100)
    middle_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100)
    contact_number = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Subject(models.Model):
    subject_code = models.CharField(max_length=30, unique=True)
    subject_name = models.CharField(max_length=150)
    description = models.TextField(blank=True)

    def __str__(self):
        return f"{self.subject_code} - {self.subject_name}"


class Section(models.Model):
    course = models.CharField(max_length=100, blank=True, default="")
    section_name = models.CharField(max_length=100, unique=True)
    grade_level = models.CharField(max_length=50)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.section_name


class AcademicYear(models.Model):
    name = models.CharField(max_length=20, unique=True)
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=False)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ["-start_date"]


class Student(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="student_profile"
    )
    student_id = models.CharField(max_length=30, unique=True)
    first_name = models.CharField(max_length=100)
    middle_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100)
    gender = models.CharField(max_length=20, blank=True)
    birth_date = models.DateField(null=True, blank=True)
    email = models.EmailField(blank=True)
    contact_number = models.CharField(max_length=20, blank=True)
    section = models.ForeignKey(
        Section,
        on_delete=models.PROTECT,
        related_name="students"
    )
    date_registered = models.DateField(auto_now_add=True)

    def __str__(self):
        return f"{self.student_id} - {self.first_name} {self.last_name}"


class TeachingAssignment(models.Model):
    teacher = models.ForeignKey(
        TeacherProfile,
        on_delete=models.PROTECT,
        related_name="teaching_assignments"
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.PROTECT,
        related_name="teaching_assignments"
    )
    section = models.ForeignKey(
        Section,
        on_delete=models.PROTECT,
        related_name="teaching_assignments"
    )
    academic_year = models.ForeignKey(
        AcademicYear,
        on_delete=models.PROTECT,
        related_name="teaching_assignments"
    )

    def __str__(self):
        return (
            f"{self.subject} - {self.section} "
            f"({self.academic_year})"
        )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=[
                    "teacher",
                    "subject",
                    "section",
                    "academic_year"
                ],
                name="unique_teaching_assignment"
            )
        ]

#Acad Records
class LessonPlan(models.Model):

    STATUS_CHOICES = [
        ("planned", "Planned"),
        ("in_progress", "In Progress"),
        ("completed", "Completed"),
    ]

    teaching_assignment = models.ForeignKey(
        TeachingAssignment,
        on_delete=models.PROTECT,
        related_name="lesson_plans"
    )
    title = models.CharField(max_length=200)
    objectives = models.TextField()
    lesson_content = models.TextField()
    planned_date = models.DateField()
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="planned"
    )
    date_created = models.DateTimeField(auto_now_add=True)
    last_updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

    class Meta:
        ordering = ["planned_date"]


class Assessment(models.Model):

    ASSESSMENT_TYPES = [
        ("quiz", "Quiz"),
        ("exam", "Examination"),
        ("performance_task", "Performance Task"),
        ("project", "Project"),
        ("activity", "Activity"),
        ("other", "Other"),
    ]

    teaching_assignment = models.ForeignKey(
        TeachingAssignment,
        on_delete=models.PROTECT,
        related_name="assessments"
    )
    title = models.CharField(max_length=200)
    assessment_type = models.CharField(
        max_length=30,
        choices=ASSESSMENT_TYPES
    )
    description = models.TextField(blank=True)
    assessment_date = models.DateField()
    total_points = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(0.01)]
    )
    date_created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

    class Meta:
        ordering = ["-assessment_date"]


class Grade(models.Model):

    assessment = models.ForeignKey(
        Assessment,
        on_delete=models.PROTECT,
        related_name="grades"
    )
    student = models.ForeignKey(
        Student,
        on_delete=models.PROTECT,
        related_name="grades"
    )
    score = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    remarks = models.TextField(blank=True)
    date_recorded = models.DateTimeField(auto_now_add=True)
    last_updated = models.DateTimeField(auto_now=True)

    def clean(self):
        super().clean()

        if self.assessment_id and self.student_id:
            assignment = self.assessment.teaching_assignment

            if self.student.section_id != assignment.section_id:
                raise ValidationError(
                    "This student does not belong to the "
                    "section assigned to this assessment."
                )

            if self.score is not None:
                if self.score > self.assessment.total_points:
                    raise ValidationError({
                        "score": "The score cannot exceed the "
                        "assessment's total possible points."
                    })

    def __str__(self):
        return f"{self.student} - {self.assessment}"

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["assessment", "student"],
                name="unique_student_assessment_grade"
            )
        ]


class Attendance(models.Model):

    STATUS_CHOICES = [
        ("present", "Present"),
        ("absent", "Absent"),
        ("late", "Late"),
        ("excused", "Excused"),
    ]

    teaching_assignment = models.ForeignKey(
        TeachingAssignment,
        on_delete=models.PROTECT,
        related_name="attendance_records"
    )
    student = models.ForeignKey(
        Student,
        on_delete=models.PROTECT,
        related_name="attendance_records"
    )
    attendance_date = models.DateField()
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="present"
    )
    remarks = models.TextField(blank=True)
    date_recorded = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()

        if self.teaching_assignment_id and self.student_id:
            if self.student.section_id != (
                self.teaching_assignment.section_id
            ):
                raise ValidationError(
                    "This student does not belong to the "
                    "section assigned to this attendance record."
                )

    def __str__(self):
        return (
            f"{self.student} - {self.attendance_date} "
            f"({self.get_status_display()})"
        )

    class Meta:
        ordering = ["-attendance_date"]
        constraints = [
            models.UniqueConstraint(
                fields=[
                    "student",
                    "teaching_assignment",
                    "attendance_date"
                ],
                name="unique_student_assignment_attendance"
            )
        ]
