
from django.urls import path
from django.contrib.auth import views as auth_views

from . import views


urlpatterns = [

    # Authentication
    path("", views.home_view, name="home"),
    path("register/", views.register, name="register"),
    path("login/", auth_views.LoginView.as_view(template_name="login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    # Cases
    path("cases/create/", views.create_case, name="create_case"),
    path("cases/<int:case_id>/", views.case_detail, name="case_detail"),
    # Invitations
    path("cases/<int:case_id>/invite/", views.invite_investigator, name="invite_investigator"),
    path("invitations/", views.my_invitations, name="my_invitations"),
    path("invitations/<int:invitation_id>/<str:response>/", views.respond_invitation, name="respond_invitation"),
    path("cases/<int:case_id>/remove/<int:investigator_id>/", views.remove_investigator, name="remove_investigator"),
    # Investigator reports
    path("cases/<int:case_id>/reports/create/", views.submit_report, name="submit_report"),
    path("reports/<int:report_id>/edit/", views.edit_report, name="edit_report"),
    path("reports/<int:report_id>/delete/", views.delete_report, name="delete_report"),
    # Supervisor report review
    path("reports/<int:report_id>/review/", views.review_report, name="review_report"),
    path("reports/<int:report_id>/decide/<str:decision>/", views.decide_report, name="decide_report"),
    # Global case file management
    path("cases/<int:case_id>/entries/create/", views.add_case_entry, name="add_case_entry"),
    path("entries/<int:entry_id>/edit/", views.edit_case_entry, name="edit_case_entry"),
    path("entries/<int:entry_id>/archive/", views.archive_case_entry, name="archive_case_entry"),
]
