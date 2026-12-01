
from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied

from .models import TeacherProfile, Student


def role_required(role_name, profile_check=None):
    """
    Reusable authorization decorator.

    Requires:
    - Authenticated user
    - Membership in the required Django Group
    - Valid profile relationship when required
    """

    def decorator(view_func):

        @wraps(view_func)
        def wrapper(request, *args, **kwargs):

            user = request.user

            if not user.is_authenticated:
                return redirect_to_login(request.get_full_path())

            if role_name == "Administrator" and user.is_superuser:
                return view_func(request, *args, **kwargs)

            if not user.groups.filter(name=role_name).exists():
                raise PermissionDenied

            if profile_check == "teacher":
                if not TeacherProfile.objects.filter(user=user).exists():
                    raise PermissionDenied

            elif profile_check == "student":
                if not Student.objects.filter(user=user).exists():
                    raise PermissionDenied

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator

administrator_required = role_required("Administrator")

teacher_required = role_required(
    "Teacher",
    profile_check="teacher"
)

student_required = role_required(
    "Student",
    profile_check="student"
)
