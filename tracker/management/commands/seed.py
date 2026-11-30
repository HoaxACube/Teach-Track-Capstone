from datetime import time

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from tracker.models import (
    AcademicYear, Assessment, ClassAssignment, ClassEnrollment, ClassSchedule,
    LessonPlan, Section, Semester, StudentProfile, StudentSection, Subject,
    TeacherProfile,
)


class Command(BaseCommand):
    help = "Create demo data for TeachTrack"

    def handle(self, *args, **opts):
        ay, _ = AcademicYear.objects.get_or_create(name="2026-2027", defaults={"is_current": True})
        sem, _ = Semester.objects.get_or_create(academic_year=ay, name="1st Sem", defaults={"is_current": True})
        sec, _ = Section.objects.get_or_create(name="BSIT-1A", defaults={"program": "BSIT", "year_level": 1})

        tuser, created = User.objects.get_or_create(
            username="teacher1", defaults={"first_name": "Maria", "last_name": "Santos"}
        )
        if created:
            tuser.set_password("teach1234")
            tuser.save()
        teacher, _ = TeacherProfile.objects.get_or_create(user=tuser, defaults={"employee_id": "T-001"})

        subjects = [("ITPS103", "Platform Technologies"), ("ITP101", "Programming 1")]
        classes = []
        for code, name in subjects:
            subj, _ = Subject.objects.get_or_create(code=code, defaults={"name": name})
            ca, _ = ClassAssignment.objects.get_or_create(
                subject=subj, section=sec, semester=sem, defaults={"teacher": teacher}
            )
            for day in (0, 2, 4):  # Mon, Wed, Fri
                ClassSchedule.objects.get_or_create(
                    class_assignment=ca, day=day, start_time=time(8), end_time=time(9)
                )
            Assessment.objects.get_or_create(
                class_assignment=ca, title="Quiz 1", defaults={"kind": "quiz", "max_score": 20}
            )
            LessonPlan.objects.get_or_create(class_assignment=ca, title="Week 1 Intro")
            classes.append(ca)

        for i in range(1, 11):
            u, created = User.objects.get_or_create(
                username=f"student{i}", defaults={"first_name": f"Student{i}", "last_name": "Demo"}
            )
            if created:
                u.set_password("stud1234")
                u.save()
            sp, _ = StudentProfile.objects.get_or_create(
                user=u, defaults={"student_id": f"2026-{i:04d}", "program": "BSIT", "year_level": 1}
            )
            StudentSection.objects.get_or_create(student=sp, semester=sem, defaults={"section": sec})
            for ca in classes:
                ClassEnrollment.objects.get_or_create(student=sp, class_assignment=ca)

        self.stdout.write(self.style.SUCCESS("Seeded. Login: teacher1 / teach1234"))