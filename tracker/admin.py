from django.contrib import admin
from .models import (
    Subject, Section, TeacherProfile, Student, ClassOffering,
    ClassSession, Attendance, Assessment, Score,
)

admin.site.register(Subject)
admin.site.register(Section)
admin.site.register(TeacherProfile)
admin.site.register(Student)
admin.site.register(ClassOffering)
admin.site.register(ClassSession)
admin.site.register(Attendance)
admin.site.register(Assessment)
admin.site.register(Score)