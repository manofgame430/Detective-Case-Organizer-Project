
from django.db import models
from django.contrib.auth.models import User

#Create your models here
class Case(models.Model):
    title = models.CharField(max_length=200)
    case_number = models.CharField(max_length=50, unique=True)
    description = models.TextField()

    supervisor = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="supervised_cases"
    )

    is_open = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        permissions = [
            ("manage_cases", "Can manage their own cases"),
            ("manage_case_members", "Can invite and remove investigators"),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.case_number} - {self.title}"


class CaseMembership(models.Model):
    case = models.ForeignKey(
        Case,
        on_delete=models.CASCADE,
        related_name="memberships"
    )

    investigator = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="case_memberships"
    )

    invited_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="created_memberships"
    )

    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["case", "investigator"],
                name="unique_case_membership"
            )
        ]

    def __str__(self):
        return f"{self.investigator.username} - {self.case.case_number}"


class CaseInvitation(models.Model):

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("accepted", "Accepted"),
        ("declined", "Declined"),
        ("cancelled", "Cancelled"),
    ]

    case = models.ForeignKey(
        Case,
        on_delete=models.CASCADE,
        related_name="invitations"
    )

    investigator = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="case_invitations"
    )

    invited_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="sent_invitations"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["case", "investigator"],
                name="unique_case_invitation"
            )
        ]

    def __str__(self):
        return f"{self.investigator.username} - {self.case.case_number}"


class CaseChangeReport(models.Model):

    ACTION_CHOICES = [
        ("add", "Add information"),
        ("update", "Update existing information"),
        ("remove", "Request removal of information"),
    ]

    STATUS_CHOICES = [
        ("pending", "Pending Review"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    ]

    case = models.ForeignKey(
        Case,
        on_delete=models.CASCADE,
        related_name="change_reports"
    )

    submitted_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="submitted_case_reports"
    )

    action = models.CharField(
        max_length=10,
        choices=ACTION_CHOICES
    )

    target_entry = models.ForeignKey(
        "CaseFileEntry",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="change_reports"
    )

    title = models.CharField(max_length=200, blank=True)

    proposed_information = models.TextField(blank=True)

    reason = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending"
    )

    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="reviewed_case_reports"
    )

    review_notes = models.TextField(blank=True)

    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        permissions = [
            ("submit_case_change", "Can submit case change reports"),
            ("review_case_change", "Can review case change reports"),
        ]
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"{self.case.case_number} - {self.title} ({self.status})"


class CaseFileEntry(models.Model):

    case = models.ForeignKey(
        Case,
        on_delete=models.CASCADE,
        related_name="file_entries"
    )

    title = models.CharField(max_length=200)

    information = models.TextField()

    category = models.CharField(
        max_length=100,
        blank=True
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="created_case_entries"
    )

    last_updated_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="updated_case_entries"
    )

    last_change_report = models.ForeignKey(
        CaseChangeReport,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_entries"
    )

    is_archived = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        permissions = [
            ("view_global_case_file", "Can view global case files"),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.case.case_number} - {self.title}"
