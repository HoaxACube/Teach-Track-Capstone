from django.conf import settings
from django.db import models


class Subject(models.Model):
    code = models.CharField(max_length=20, unique=True)    # ITPS101
    title = models.CharField(max_length=120)

    def __str__(self):
        return self.code


class Section(models.Model):
    program = models.CharField(max_length=20)               # IT
    year_level = models.PositiveSmallIntegerField()         # 3
    name = models.CharField(max_length=5)                   # C

    class Meta:
        unique_together = ("program", "year_level", "name")

    def __str__(self):
        return f"{self.program} {self.year_level}{self.name}"   # IT 3C


class TeacherProfile(models.Model):
    """Admin creates a user, then a TeacherProfile for them, to mark them as faculty."""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class Student(models.Model):
    student_id = models.CharField(max_length=20, unique=True)   # 2026-0001
    first_name = models.CharField(max_length=60)
    last_name = models.CharField(max_length=60)
    section = models.ForeignKey(Section, on_delete=models.PROTECT)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="studentprofile",
    )

    def __str__(self):
        return f"{self.student_id} · {self.last_name}, {self.first_name}"


class ClassOffering(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT)
    section = models.ForeignKey(Section, on_delete=models.PROTECT)
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        limit_choices_to={"teacherprofile__isnull": False},
    )
    semester = models.CharField(max_length=20)               # "2026-1st"

    class Meta:
        unique_together = ("subject", "section", "semester")

    def __str__(self):
        return f"{self.subject} · {self.section} ({self.teacher})"


class ClassSession(models.Model):
    class_offering = models.ForeignKey(ClassOffering, on_delete=models.CASCADE)
    date = models.DateField()

    class Meta:
        unique_together = ("class_offering", "date")
        ordering = ["-date"]

    def __str__(self):
        return f"{self.class_offering} on {self.date}"


class Attendance(models.Model):
    PRESENT, ABSENT, LATE, EXCUSED = "P", "A", "L", "E"
    STATUS_CHOICES = [
        (PRESENT, "Present"),
        (ABSENT, "Absent"),
        (LATE, "Late"),
        (EXCUSED, "Excused"),
    ]

    session = models.ForeignKey(ClassSession, on_delete=models.CASCADE)
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    status = models.CharField(max_length=1, choices=STATUS_CHOICES, default=PRESENT)

    class Meta:
        unique_together = ("session", "student")

    def __str__(self):
        return f"{self.student} · {self.get_status_display()}"


class Assessment(models.Model):
    KINDS = [("quiz", "Quiz"), ("activity", "Activity"), ("exam", "Exam")]

    class_offering = models.ForeignKey(ClassOffering, on_delete=models.CASCADE)
    title = models.CharField(max_length=120)
    kind = models.CharField(max_length=10, choices=KINDS, default="quiz")
    max_score = models.DecimalField(max_digits=6, decimal_places=2)
    date = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"{self.title} ({self.class_offering})"


class Score(models.Model):
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE)
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    raw_score = models.DecimalField(max_digits=6, decimal_places=2)

    class Meta:
        unique_together = ("assessment", "student")

    def __str__(self):
        return f"{self.student}: {self.raw_score}/{self.assessment.max_score}"