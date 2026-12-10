
from django.urls import path
from django.contrib.auth import views as auth_views
from . import views


urlpatterns = [
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="login.html"
        ),
        name="login"
    ),
    
    path(
        "register/",
        views.register,
        name="register"
    ),

    path(
        "logout/",
        auth_views.LogoutView.as_view(
            next_page="login"
        ),
        name="logout"
    ),

    path("", views.dashboard, name="dashboard"),

    path("subjects/", views.subjects, name="subjects"),
    path("subjects/<int:pk>/edit/", views.subject_edit, name="subject_edit"),
    path("subjects/<int:pk>/delete/", views.subject_delete, name="subject_delete"),
    path("teaching-assignments/<int:pk>/delete/", views.teaching_assignment_delete, name="teaching_assignment_delete"),
    path("lesson-plans/", views.lesson_plans, name="lesson_plans"),
    path("students/", views.students, name="students"),
    path("grades/", views.grades, name="grades"),
    path("attendance/", views.attendance, name="attendance"),
    path("settings/", views.settings, name="settings"),
]
