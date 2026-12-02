
from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission


class Command(BaseCommand):

    help = "Create the Investigator and Investigative Supervisor groups."

    def handle(self, *args, **options):

        role_permissions = {

            "Investigators": [
                "view_case",
                "view_casefileentry",
                "view_global_case_file",
                "view_caseinvitation",
                "add_casechangereport",
                "view_casechangereport",
                "change_casechangereport",
                "delete_casechangereport",
                "submit_case_change",
            ],

            "Investigative Supervisors": [
                "add_case",
                "view_case",
                "change_case",
                "delete_case",
                "manage_cases",
                "manage_case_members",

                "add_caseinvitation",
                "view_caseinvitation",
                "change_caseinvitation",
                "delete_caseinvitation",

                "view_casechangereport",
                "change_casechangereport",
                "review_case_change",

                "add_casefileentry",
                "view_casefileentry",
                "change_casefileentry",
                "delete_casefileentry",
                "view_global_case_file",
            ],
        }

        for group_name, permission_codes in role_permissions.items():

            group, created = Group.objects.get_or_create(
                name=group_name
            )

            permissions = []

            for code in permission_codes:

                permission = Permission.objects.get(
                    content_type__app_label="app",
                    codename=code
                )

                permissions.append(permission)

            group.permissions.set(permissions)

            self.stdout.write(
                self.style.SUCCESS(
                    f"Successfully configured {group_name}"
                )
            )
