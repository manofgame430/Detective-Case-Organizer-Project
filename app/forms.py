
from django import forms
from django.contrib.auth.models import User, Group
from django.contrib.auth.forms import UserCreationForm

from .models import (
    Case,
    CaseInvitation,
    CaseChangeReport,
    CaseFileEntry,
    CaseMembership,
)


class RegisterForm(UserCreationForm):

    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = [
            "username",
            "email",
            "password1",
            "password2",
        ]

    def save(self, commit=True):
        user = super().save(commit=commit)

        if commit:
            group, created = Group.objects.get_or_create(
                name="Investigators"
            )
            user.groups.add(group)

        return user


class CaseForm(forms.ModelForm):

    class Meta:
        model = Case
        fields = [
            "title",
            "case_number",
            "description",
        ]

        widgets = {
            "description": forms.Textarea(attrs={
                "rows": 5
            })
        }


class CaseInvitationForm(forms.Form):

    username = forms.CharField(
        max_length=150,
        label="Investigator username"
    )

    def __init__(self, *args, **kwargs):
        self.case = kwargs.pop("case")
        super().__init__(*args, **kwargs)

    def clean_username(self):
        username = self.cleaned_data["username"]

        try:
            investigator = User.objects.get(
                username=username
            )
        except User.DoesNotExist:
            raise forms.ValidationError(
                "This username does not exist."
            )

        if not investigator.groups.filter(
            name="Investigators"
        ).exists():
            raise forms.ValidationError(
                "This user is not an investigator."
            )

        if CaseMembership.objects.filter(
            case=self.case,
            investigator=investigator
        ).exists():
            raise forms.ValidationError(
                "This investigator already belongs to this case."
            )

        if CaseInvitation.objects.filter(
            case=self.case,
            investigator=investigator,
            status="pending"
        ).exists():
            raise forms.ValidationError(
                "An invitation is already pending."
            )

        return investigator


class CaseChangeReportForm(forms.ModelForm):

    target_entry = forms.ModelChoiceField(
        queryset=CaseFileEntry.objects.none(),
        required=False,
        label="Existing case-file entry"
    )

    class Meta:
        model = CaseChangeReport

        fields = [
            "action",
            "target_entry",
            "title",
            "proposed_information",
            "reason",
        ]

        widgets = {
            "proposed_information": forms.Textarea(attrs={
                "rows": 6
            }),
            "reason": forms.Textarea(attrs={
                "rows": 4
            }),
        }

    def __init__(self, *args, **kwargs):
        self.case = kwargs.pop("case")
        super().__init__(*args, **kwargs)

        self.fields["target_entry"].queryset = (
            CaseFileEntry.objects.filter(
                case=self.case,
                is_archived=False
            )
        )

    def clean(self):
        cleaned_data = super().clean()

        action = cleaned_data.get("action")
        target = cleaned_data.get("target_entry")
        title = cleaned_data.get("title")
        information = cleaned_data.get(
            "proposed_information"
        )

        if action == "add":
            if target:
                self.add_error(
                    "target_entry",
                    "A new entry should not reference an existing entry."
                )

            if not title:
                self.add_error(
                    "title",
                    "A title is required for new information."
                )

            if not information:
                self.add_error(
                    "proposed_information",
                    "Please provide the proposed information."
                )

        elif action in ["update", "remove"]:

            if not target:
                self.add_error(
                    "target_entry",
                    "Please select an existing case-file entry."
                )

            elif target.case_id != self.case.id:
                self.add_error(
                    "target_entry",
                    "You cannot change information from another case."
                )

            if action == "update":

                if not title:
                    self.add_error(
                        "title",
                        "A new title is required."
                    )

                if not information:
                    self.add_error(
                        "proposed_information",
                        "Please provide the replacement information."
                    )

        return cleaned_data


class CaseFileEntryForm(forms.ModelForm):

    class Meta:
        model = CaseFileEntry
        fields = [
            "title",
            "information",
            "category",
        ]

        widgets = {
            "information": forms.Textarea(attrs={
                "rows": 6
            })
        }


class ReviewReportForm(forms.Form):

    review_notes = forms.CharField(
        required=False,
        label="Review notes",
        widget=forms.Textarea(attrs={
            "rows": 4
        })
    )
