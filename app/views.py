
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import (
    Case,
    CaseMembership,
    CaseInvitation,
    CaseChangeReport,
    CaseFileEntry,
)

from .forms import (
    RegisterForm,
    CaseForm,
    CaseInvitationForm,
    CaseChangeReportForm,
    CaseFileEntryForm,
    ReviewReportForm,
)


# ==========================================
# ROLE AND PERMISSION CHECKS
# ==========================================

def is_supervisor(user):
    return (
        user.is_superuser
        or user.has_perm("app.manage_cases")
    )


def is_investigator(user):
    return (
        not is_supervisor(user)
        and user.has_perm("app.submit_case_change")
    )


def require_supervisor(user):

    if not is_supervisor(user):
        raise PermissionDenied


def require_investigator(user):

    if not is_investigator(user):
        raise PermissionDenied


def get_user_case(request, case_id):

    case = get_object_or_404(
        Case,
        id=case_id
    )

    if is_supervisor(request.user):

        if (
            not request.user.is_superuser
            and case.supervisor != request.user
        ):
            raise PermissionDenied

    elif is_investigator(request.user):

        if not CaseMembership.objects.filter(
            case=case,
            investigator=request.user
        ).exists():

            raise PermissionDenied

    else:
        raise PermissionDenied

    return case


# ==========================================
# REGISTRATION
# ==========================================

def register(request):

    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":

        form = RegisterForm(request.POST)

        if form.is_valid():

            user = form.save()

            login(request, user)

            messages.success(
                request,
                "Your investigator account has been created."
            )

            return redirect("home")

    else:

        form = RegisterForm()

    return render(
        request,
        "register.html",
        {"form": form}
    )


# ==========================================
# HOME DASHBOARD
# ==========================================

@login_required
def home_view(request):

    if is_supervisor(request.user):

        cases = Case.objects.filter(
            supervisor=request.user
        )

        return render(
            request,
            "home.html",
            {
                "is_supervisor": True,
                "cases": cases,
            }
        )

    require_investigator(request.user)

    memberships = CaseMembership.objects.filter(
        investigator=request.user
    ).select_related("case")

    return render(
        request,
        "home.html",
        {
            "is_supervisor": False,
            "memberships": memberships,
        }
    )


# ==========================================
# CREATE NEW CASE
# SUPERVISOR ONLY
# ==========================================

@login_required
def create_case(request):

    require_supervisor(request.user)

    if not request.user.has_perm("app.add_case"):
        raise PermissionDenied

    if request.method == "POST":

        form = CaseForm(request.POST)

        if form.is_valid():

            case = form.save(commit=False)

            case.supervisor = request.user

            case.save()

            messages.success(
                request,
                "Your new case has been created."
            )

            return redirect(
                "case_detail",
                case_id=case.id
            )

    else:

        form = CaseForm()

    return render(
        request,
        "case_form.html",
        {"form": form}
    )


# ==========================================
# VIEW CASE
# ==========================================

@login_required
def case_detail(request, case_id):

    case = get_user_case(request, case_id)

    if not request.user.has_perm(
        "app.view_global_case_file"
    ):
        raise PermissionDenied

    entries = CaseFileEntry.objects.filter(
        case=case,
        is_archived=False
    ).select_related(
        "created_by",
        "last_updated_by",
        "last_change_report"
    )

    if is_supervisor(request.user):

        reports = CaseChangeReport.objects.filter(
            case=case
        ).select_related(
            "submitted_by",
            "reviewed_by",
            "target_entry"
        )

        members = CaseMembership.objects.filter(
            case=case
        ).select_related("investigator")

        archived_entries = CaseFileEntry.objects.filter(
            case=case,
            is_archived=True
        )

        return render(
            request,
            "case_detail.html",
            {
                "case": case,
                "entries": entries,
                "reports": reports,
                "members": members,
                "archived_entries": archived_entries,
                "is_supervisor": True,
            }
        )

    own_reports = CaseChangeReport.objects.filter(
        case=case,
        submitted_by=request.user
    )

    return render(
        request,
        "case_detail.html",
        {
            "case": case,
            "entries": entries,
            "reports": own_reports,
            "is_supervisor": False,
        }
    )


# ==========================================
# INVITE INVESTIGATOR
# SUPERVISOR ONLY
# ==========================================

@login_required
def invite_investigator(request, case_id):

    require_supervisor(request.user)

    if not request.user.has_perm(
        "app.manage_case_members"
    ):
        raise PermissionDenied

    case = get_user_case(request, case_id)

    if not case.is_open:
        messages.error(request, "This case is closed.")
        return redirect("case_detail", case_id=case.id)

    if request.method == "POST":

        form = CaseInvitationForm(
            request.POST,
            case=case
        )

        if form.is_valid():

            investigator = form.cleaned_data["username"]

            CaseInvitation.objects.update_or_create(
                case=case,
                investigator=investigator,
                defaults={
                    "invited_by": request.user,
                    "status": "pending",
                    "responded_at": None,
                }
            )

            messages.success(
                request,
                "The investigator has been invited."
            )

            return redirect(
                "case_detail",
                case_id=case.id
            )

    else:

        form = CaseInvitationForm(case=case)

    return render(
        request,
        "invite_form.html",
        {
            "form": form,
            "case": case,
        }
    )


# ==========================================
# VIEW INVESTIGATOR INVITATIONS
# ==========================================

@login_required
def my_invitations(request):

    require_investigator(request.user)

    invitations = CaseInvitation.objects.filter(
        investigator=request.user,
        status="pending"
    ).select_related(
        "case",
        "invited_by"
    )

    return render(
        request,
        "invitations.html",
        {"invitations": invitations}
    )


# ==========================================
# ACCEPT OR DECLINE INVITATION
# ==========================================

@login_required
@require_POST
@transaction.atomic
def respond_invitation(request, invitation_id, response):

    require_investigator(request.user)

    if response not in ["accept", "decline"]:
        raise PermissionDenied

    invitation = get_object_or_404(
        CaseInvitation.objects.select_for_update(),
        id=invitation_id,
        investigator=request.user,
        status="pending"
    )

    if response == "accept":

        if not invitation.case.is_open:

            messages.error(
                request,
                "This case is no longer open."
            )

            return redirect("my_invitations")

        CaseMembership.objects.get_or_create(
            case=invitation.case,
            investigator=request.user,
            defaults={
                "invited_by": invitation.invited_by
            }
        )

        invitation.status = "accepted"

    else:

        invitation.status = "declined"

    invitation.responded_at = timezone.now()

    invitation.save()

    messages.success(
        request,
        "Your invitation response has been recorded."
    )

    return redirect("my_invitations")


# ==========================================
# REMOVE INVESTIGATOR FROM CASE
# SUPERVISOR ONLY
# ==========================================

@login_required
@require_POST
def remove_investigator(request, case_id, investigator_id):

    require_supervisor(request.user)

    if not request.user.has_perm(
        "app.manage_case_members"
    ):
        raise PermissionDenied

    case = get_user_case(request, case_id)

    membership = get_object_or_404(
        CaseMembership,
        case=case,
        investigator_id=investigator_id
    )

    membership.delete()

    messages.success(
        request,
        "Investigator removed from the case."
    )

    return redirect(
        "case_detail",
        case_id=case.id
    )


# ==========================================
# SUBMIT CHANGE REPORT
# INVESTIGATOR ONLY
# ==========================================

@login_required
def submit_report(request, case_id):

    require_investigator(request.user)

    case = get_user_case(request, case_id)

    if not case.is_open:
        messages.error(request, "This case is closed.")
        return redirect("case_detail", case_id=case.id)

    if request.method == "POST":

        form = CaseChangeReportForm(
            request.POST,
            case=case
        )

        if form.is_valid():

            report = form.save(commit=False)

            report.case = case
            report.submitted_by = request.user

            report.save()

            messages.success(
                request,
                "Your report has been submitted."
            )

            return redirect(
                "case_detail",
                case_id=case.id
            )

    else:

        form = CaseChangeReportForm(case=case)

    return render(
        request,
        "report_form.html",
        {
            "form": form,
            "case": case,
        }
    )


# ==========================================
# UPDATE OWN PENDING REPORT
# ==========================================

@login_required
def edit_report(request, report_id):

    require_investigator(request.user)

    report = get_object_or_404(
        CaseChangeReport,
        id=report_id,
        submitted_by=request.user,
        status="pending"
    )

    case = get_user_case(request, report.case_id)

    if request.method == "POST":

        form = CaseChangeReportForm(
            request.POST,
            instance=report,
            case=case
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Your report has been updated."
            )

            return redirect(
                "case_detail",
                case_id=case.id
            )

    else:

        form = CaseChangeReportForm(
            instance=report,
            case=case
        )

    return render(
        request,
        "report_form.html",
        {
            "form": form,
            "case": case,
        }
    )


# ==========================================
# DELETE OWN PENDING REPORT
# ==========================================

@login_required
@require_POST
def delete_report(request, report_id):

    require_investigator(request.user)

    report = get_object_or_404(
        CaseChangeReport,
        id=report_id,
        submitted_by=request.user,
        status="pending"
    )

    case = get_user_case(request, report.case_id)

    report.delete()

    messages.success(
        request,
        "Your pending report has been deleted."
    )

    return redirect(
        "case_detail",
        case_id=case.id
    )


# ==========================================
# REVIEW REPORT
# SUPERVISOR ONLY
# ==========================================

@login_required
def review_report(request, report_id):

    require_supervisor(request.user)

    if not request.user.has_perm(
        "app.review_case_change"
    ):
        raise PermissionDenied

    report = get_object_or_404(
        CaseChangeReport.objects.select_related(
            "case",
            "submitted_by",
            "target_entry"
        ),
        id=report_id
    )

    get_user_case(request, report.case_id)

    return render(
        request,
        "review_report.html",
        {"report": report}
    )


# ==========================================
# APPROVE OR REJECT REPORT
# SUPERVISOR ONLY
# ==========================================

@login_required
@require_POST
@transaction.atomic
def decide_report(request, report_id, decision):

    require_supervisor(request.user)

    if not request.user.has_perm(
        "app.review_case_change"
    ):
        raise PermissionDenied

    if decision not in ["approve", "reject"]:
        raise PermissionDenied

    report = get_object_or_404(
        CaseChangeReport.objects.select_for_update(),
        id=report_id
    )

    case = get_user_case(request, report.case_id)

    if report.status != "pending":

        messages.error(
            request,
            "This report has already been reviewed."
        )

        return redirect(
            "case_detail",
            case_id=case.id
        )

    form = ReviewReportForm(request.POST)

    if not form.is_valid():

        messages.error(
            request,
            "Please check the review form."
        )

        return redirect(
            "review_report",
            report_id=report.id
        )

    report.review_notes = form.cleaned_data["review_notes"]

    if decision == "approve":

        # ADD NEW INFORMATION

        if report.action == "add":

            CaseFileEntry.objects.create(
                case=case,
                title=report.title,
                information=report.proposed_information,
                created_by=request.user,
                last_updated_by=request.user,
                last_change_report=report,
            )

        # UPDATE EXISTING INFORMATION

        elif report.action == "update":

            entry = get_object_or_404(
                CaseFileEntry.objects.select_for_update(),
                id=report.target_entry_id,
                case=case,
                is_archived=False
            )

            entry.title = report.title
            entry.information = report.proposed_information
            entry.last_updated_by = request.user
            entry.last_change_report = report

            entry.save()

        # ARCHIVE INFORMATION

        elif report.action == "remove":

            entry = get_object_or_404(
                CaseFileEntry.objects.select_for_update(),
                id=report.target_entry_id,
                case=case,
                is_archived=False
            )

            entry.is_archived = True
            entry.last_updated_by = request.user
            entry.last_change_report = report

            entry.save()

        report.status = "approved"

        messages.success(
            request,
            "Report approved. The global case file has been updated."
        )

    else:

        report.status = "rejected"

        messages.success(
            request,
            "Report rejected. The global case file was not changed."
        )

    report.reviewed_by = request.user
    report.reviewed_at = timezone.now()

    report.save()

    return redirect(
        "case_detail",
        case_id=case.id
    )


# ==========================================
# SUPERVISOR: ADD CASE FILE ENTRY
# ==========================================

@login_required
def add_case_entry(request, case_id):

    require_supervisor(request.user)

    if not request.user.has_perm("app.add_casefileentry"):
        raise PermissionDenied

    case = get_user_case(request, case_id)

    if request.method == "POST":

        form = CaseFileEntryForm(request.POST)

        if form.is_valid():

            entry = form.save(commit=False)

            entry.case = case
            entry.created_by = request.user
            entry.last_updated_by = request.user

            entry.save()

            messages.success(
                request,
                "Information added to the global case file."
            )

            return redirect(
                "case_detail",
                case_id=case.id
            )

    else:

        form = CaseFileEntryForm()

    return render(
        request,
        "case_entry_form.html",
        {
            "form": form,
            "case": case,
        }
    )


# ==========================================
# SUPERVISOR: EDIT CASE FILE ENTRY
# ==========================================

@login_required
def edit_case_entry(request, entry_id):

    require_supervisor(request.user)

    if not request.user.has_perm(
        "app.change_casefileentry"
    ):
        raise PermissionDenied

    entry = get_object_or_404(
        CaseFileEntry,
        id=entry_id,
        is_archived=False
    )

    case = get_user_case(request, entry.case_id)

    if request.method == "POST":

        form = CaseFileEntryForm(
            request.POST,
            instance=entry
        )

        if form.is_valid():

            updated_entry = form.save(commit=False)
            updated_entry.last_updated_by = request.user
            updated_entry.save()

            messages.success(
                request,
                "Case-file information updated."
            )

            return redirect(
                "case_detail",
                case_id=case.id
            )

    else:

        form = CaseFileEntryForm(instance=entry)

    return render(
        request,
        "case_entry_form.html",
        {
            "form": form,
            "case": case,
            "entry": entry,
        }
    )


# ==========================================
# SUPERVISOR: ARCHIVE CASE FILE ENTRY
# ==========================================

@login_required
@require_POST
def archive_case_entry(request, entry_id):

    require_supervisor(request.user)

    if not request.user.has_perm(
        "app.delete_casefileentry"
    ):
        raise PermissionDenied

    entry = get_object_or_404(
        CaseFileEntry,
        id=entry_id,
        is_archived=False
    )

    case = get_user_case(request, entry.case_id)

    entry.is_archived = True
    entry.last_updated_by = request.user
    entry.save()

    messages.success(
        request,
        "Case-file entry archived."
    )

    return redirect(
        "case_detail",
        case_id=case.id
    )
