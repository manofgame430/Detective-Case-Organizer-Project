from django.contrib import admin
from .models import *

#Register your models here
@admin.register(Case)
class CaseAdmin(admin.ModelAdmin):
    list_display = (
        "case_number",
        "title",
        "supervisor",
        "is_open",
        "created_at",
    )

    list_filter = ("is_open",)
    search_fields = ("case_number", "title")


@admin.register(CaseMembership)
class CaseMembershipAdmin(admin.ModelAdmin):
    list_display = (
        "case",
        "investigator",
        "invited_by",
        "joined_at",
    )


@admin.register(CaseInvitation)
class CaseInvitationAdmin(admin.ModelAdmin):
    list_display = (
        "case",
        "investigator",
        "invited_by",
        "status",
        "created_at",
    )

    list_filter = ("status",)


@admin.register(CaseChangeReport)
class CaseChangeReportAdmin(admin.ModelAdmin):
    list_display = (
        "case",
        "title",
        "submitted_by",
        "action",
        "status",
        "reviewed_by",
    )

    list_filter = ("status", "action")
    search_fields = ("title", "submitted_by__username")


@admin.register(CaseFileEntry)
class CaseFileEntryAdmin(admin.ModelAdmin):
    list_display = (
        "case",
        "title",
        "created_by",
        "last_updated_by",
        "is_archived",
    )

    list_filter = ("is_archived",)
    search_fields = ("title", "information")
