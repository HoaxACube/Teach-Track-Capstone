
from django import forms
from .models import Student, Subject, TeachingAssignment, TeacherProfile, Section, AcademicYear, LessonPlan, Assessment


class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = [
            "student_id",
            "first_name",
            "middle_name",
            "last_name",
            "gender",
            "birth_date",
            "email",
            "contact_number",
            "section",
        ]

        widgets = {
            "student_id": forms.TextInput(attrs={
                "placeholder": "Enter assigned Student ID",
            }),
            "first_name": forms.TextInput(attrs={
                "placeholder": "First name",
            }),
            "middle_name": forms.TextInput(attrs={
                "placeholder": "Middle name (optional)",
            }),
            "last_name": forms.TextInput(attrs={
                "placeholder": "Last name",
            }),
            "birth_date": forms.DateInput(attrs={
                "type": "date",
            }),
            "email": forms.EmailInput(attrs={
                "placeholder": "Email address",
            }),
            "contact_number": forms.TextInput(attrs={
                "placeholder": "Contact number",
            }),
        }


class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = ["subject_code", "subject_name", "description"]
        widgets = {
            "subject_code": forms.TextInput(attrs={"placeholder": "e.g. IT101"}),
            "subject_name": forms.TextInput(attrs={"placeholder": "Subject name"}),
            "description": forms.Textarea(attrs={"rows": 3, "placeholder": "Optional subject description"}),
        }


class TeachingAssignmentForm(forms.ModelForm):
    class Meta:
        model = TeachingAssignment
        fields = ["teacher", "subject", "section", "academic_year"]
        labels = {
            "teacher": "Teacher",
            "subject": "Subject",
            "section": "Section",
            "academic_year": "Academic year",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["teacher"].queryset = TeacherProfile.objects.select_related("user").order_by("last_name", "first_name")
        self.fields["subject"].queryset = Subject.objects.order_by("subject_code")
        self.fields["section"].queryset = Section.objects.order_by("section_name")
        self.fields["academic_year"].queryset = AcademicYear.objects.order_by("-start_date")
        active_year = AcademicYear.objects.filter(is_active=True).first()
        if active_year and not self.instance.pk and not self.initial.get("academic_year"):
            self.initial["academic_year"] = active_year.pk


class LessonPlanForm(forms.ModelForm):
    class Meta:
        model = LessonPlan
        fields = [
            "teaching_assignment",
            "title",
            "objectives",
            "lesson_content",
            "planned_date",
            "status",
        ]
        labels = {
            "teaching_assignment": "Teaching assignment",
            "title": "Lesson plan title",
            "objectives": "Learning objectives",
            "lesson_content": "Lesson content / activities",
            "planned_date": "Planned date",
            "status": "Status",
        }
        widgets = {
            "title": forms.TextInput(attrs={
                "placeholder": "Enter lesson plan title",
            }),
            "objectives": forms.Textarea(attrs={
                "rows": 3,
                "placeholder": "What should students learn?",
            }),
            "lesson_content": forms.Textarea(attrs={
                "rows": 5,
                "placeholder": "Describe the lesson, topics, and activities",
            }),
            "planned_date": forms.DateInput(attrs={
                "type": "date",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["teaching_assignment"].queryset = TeachingAssignment.objects.none()
        self.fields["teaching_assignment"].label_from_instance = (
            lambda assignment: (
                f"{assignment.subject.subject_code} — "
                f"{assignment.subject.subject_name} | "
                f"{assignment.section.section_name} | "
                f"{assignment.academic_year.name}"
            )
        )



class AssessmentForm(forms.ModelForm):
    class Meta:
        model = Assessment
        fields = [
            "teaching_assignment",
            "title",
            "assessment_type",
            "description",
            "assessment_date",
            "total_points",
        ]
        labels = {
            "teaching_assignment": "Teaching assignment",
            "title": "Assessment title",
            "assessment_type": "Assessment type",
            "description": "Description",
            "assessment_date": "Assessment date",
            "total_points": "Total possible points",
        }
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "e.g. Chapter 1 Quiz"}),
            "description": forms.Textarea(attrs={
                "rows": 3,
                "placeholder": "Optional assessment details",
            }),
            "assessment_date": forms.DateInput(attrs={"type": "date"}),
            "total_points": forms.NumberInput(attrs={
                "min": "0.01",
                "step": "0.01",
                "placeholder": "e.g. 50",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["teaching_assignment"].queryset = TeachingAssignment.objects.none()
        self.fields["teaching_assignment"].label_from_instance = (
            lambda assignment: (
                f"{assignment.subject.subject_code} — "
                f"{assignment.subject.subject_name} | "
                f"{assignment.section.section_name} | "
                f"{assignment.academic_year.name}"
            )
        )


class AttendanceSessionForm(forms.Form):
    teaching_assignment = forms.ModelChoiceField(
        queryset=TeachingAssignment.objects.none(),
        label="Teaching Assignment",
        empty_label="Select a teaching assignment",
    )

    attendance_date = forms.DateField(
        label="Attendance Date",
        widget=forms.DateInput(attrs={"type": "date"}),
    )

    def __init__(self, *args, **kwargs):
        assignments = kwargs.pop("assignments", TeachingAssignment.objects.none())
        super().__init__(*args, **kwargs)

        self.fields["teaching_assignment"].queryset = assignments
        self.fields["teaching_assignment"].label_from_instance = (
            lambda assignment: (
                f"{assignment.subject.subject_code} — "
                f"{assignment.subject.subject_name} | "
                f"{assignment.section.section_name} | "
                f"{assignment.academic_year.name}"
            )
        )
