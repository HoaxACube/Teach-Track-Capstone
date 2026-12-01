from django.test import TestCase

from django.test import TestCase, RequestFactory
from django.contrib.auth.models import User, Group, AnonymousUser
from django.http import HttpResponse
from django.core.exceptions import PermissionDenied

from .models import TeacherProfile, Student, Section
from .decorators import (
    administrator_required,
    teacher_required,
    student_required,
)


@administrator_required
def admin_test_view(request):
    return HttpResponse("Administrator access granted")


@teacher_required
def teacher_test_view(request):
    return HttpResponse("Teacher access granted")


@student_required
def student_test_view(request):
    return HttpResponse("Student access granted")


class RoleAuthorizationTests(TestCase):

    def setUp(self):
        self.factory = RequestFactory()

        self.admin_group = Group.objects.create(name="Administrator")
        self.teacher_group = Group.objects.create(name="Teacher")
        self.student_group = Group.objects.create(name="Student")

        self.admin = User.objects.create_user(
            username="testadmin",
            password="testpassword"
        )
        self.admin.groups.add(self.admin_group)

        self.teacher = User.objects.create_user(
            username="testteacher",
            password="testpassword"
        )
        self.teacher.groups.add(self.teacher_group)

        TeacherProfile.objects.create(
            user=self.teacher,
            employee_id="TEST001",
            first_name="John",
            last_name="Teacher"
        )

        self.student = User.objects.create_user(
            username="teststudent",
            password="testpassword"
        )
        self.student.groups.add(self.student_group)

        section = Section.objects.create(
            section_name="Test Section",
            grade_level="Grade 12"
        )

        Student.objects.create(
            user=self.student,
            student_id="STU001",
            first_name="Jane",
            last_name="Student",
            section=section
        )

    def make_request(self, user):
        request = self.factory.get("/protected/")
        request.user = user
        return request


    def test_administrator_group_can_access(self):
        response = admin_test_view(
            self.make_request(self.admin)
        )
        self.assertEqual(response.status_code, 200)

    def test_superuser_can_access_without_group(self):
        superuser = User.objects.create_superuser(
            username="superadmin",
            password="testpassword"
        )

        response = admin_test_view(
            self.make_request(superuser)
        )
        self.assertEqual(response.status_code, 200)


    def test_teacher_with_group_and_profile_can_access(self):
        response = teacher_test_view(
            self.make_request(self.teacher)
        )
        self.assertEqual(response.status_code, 200)

    def test_teacher_without_profile_is_denied(self):
        user = User.objects.create_user(
            username="teacherwithoutprofile",
            password="testpassword"
        )
        user.groups.add(self.teacher_group)

        with self.assertRaises(PermissionDenied):
            teacher_test_view(self.make_request(user))


    def test_student_with_group_and_profile_can_access(self):
        response = student_test_view(
            self.make_request(self.student)
        )
        self.assertEqual(response.status_code, 200)

    def test_student_without_profile_is_denied(self):
        user = User.objects.create_user(
            username="studentwithoutprofile",
            password="testpassword"
        )
        user.groups.add(self.student_group)

        with self.assertRaises(PermissionDenied):
            student_test_view(self.make_request(user))


    def test_student_cannot_access_teacher_view(self):
        with self.assertRaises(PermissionDenied):
            teacher_test_view(self.make_request(self.student))

    def test_teacher_cannot_access_student_view(self):
        with self.assertRaises(PermissionDenied):
            student_test_view(self.make_request(self.teacher))


    def test_anonymous_user_is_redirected_to_login(self):
        request = self.make_request(AnonymousUser())

        response = admin_test_view(request)

        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response.url)
