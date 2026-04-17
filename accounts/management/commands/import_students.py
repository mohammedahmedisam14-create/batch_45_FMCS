from pathlib import Path

import pandas as pd
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError

from accounts.models import Student


def _normalize_digits(value: str) -> str:
    if value is None:
        return ""
    translation = str.maketrans(
        "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
        "01234567890123456789",
    )
    return str(value).translate(translation)


class Command(BaseCommand):
    help = "Import students from students.xlsx (columns: Name, Student_ID)"

    def add_arguments(self, parser):
        parser.add_argument("--path", type=str, default=None)
        parser.add_argument("--reset-passwords", action="store_true", default=False)

    def handle(self, *args, **options):
        path_value = options.get("path")
        if path_value:
            excel_path = Path(path_value)
        else:
            excel_path = Path(settings.BASE_DIR).parent / "students.xlsx"

        if not excel_path.exists():
            raise CommandError(f"File not found: {excel_path}")

        df = pd.read_excel(excel_path)
        columns = {str(c).strip(): c for c in df.columns}
        name_col = columns.get("Name") or columns.get("name")
        student_id_col = (
            columns.get("Student_ID")
            or columns.get("StudentID")
            or columns.get("SeatNumber")
            or columns.get("seat_number")
            or columns.get("student_id")
        )
        if not name_col or not student_id_col:
            raise CommandError("Missing columns. Required: Name و Student_ID")

        User = get_user_model()
        created_students = 0
        updated_students = 0
        reset_passwords = bool(options.get("reset_passwords"))

        for _, row in df.iterrows():
            name = str(row[name_col]).strip()
            student_id = _normalize_digits(str(row[student_id_col])).strip()
            if not name or not student_id:
                continue

            user, user_created = User.objects.get_or_create(username=student_id)
            if user_created or reset_passwords:
                user.password = make_password(student_id)
                user.save(update_fields=["password"])

            student, created = Student.objects.get_or_create(
                student_id=student_id,
                defaults={"name": name, "user": user},
            )
            if created:
                created_students += 1
            else:
                updated = False
                if student.user_id != user.id:
                    student.user = user
                    updated = True
                if student.name != name:
                    student.name = name
                    updated = True
                if updated:
                    student.save(update_fields=["user", "name"])
                    updated_students += 1

        self.stdout.write(f"Created students: {created_students}")
        self.stdout.write(f"Updated students: {updated_students}")
