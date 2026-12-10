
from django import forms
from .models import Student, Subject, TeachingAssignment, TeacherProfile, Section, AcademicYear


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
