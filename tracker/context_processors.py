def account_role(request):
    """Expose the signed-in account role to shared templates."""
    user = request.user
    if not user.is_authenticated:
        role = "Guest"
    elif (user.is_superuser or user.is_staff
          or user.groups.filter(name="Administrator").exists()):
        role = "Administrator"
    elif hasattr(user, "teacher_profile"):
        role = "Teacher"
    elif hasattr(user, "student_profile"):
        role = "Student"
    else:
        role = "Unassigned"
    return {"teachtrack_account_role": role}
