from django.utils import timezone

from .models import StudentDetails


def is_user_eligible(user):
    """
    Check whether a user is currently eligible to use BuyIt.

    Students can use BuyIt until and including their
    expected graduation date.

    Teachers and Staff are not affected by graduation dates.
    """

    if not user.is_active:
        return False

    if user.user_type == "student":
        try:
            student_details = user.student_details
        except StudentDetails.DoesNotExist:
            return False

        today = timezone.localdate()

        return today <= student_details.expected_graduation_date

    return user.user_type in ["teacher", "staff"]


def deactivate_graduated_students():
    """
    Deactivate student accounts starting from the day
    after their expected graduation date.

    Historical account information is preserved.
    """

    today = timezone.localdate()

    graduated_students = StudentDetails.objects.filter(
        expected_graduation_date__lt=today,
        user__is_active=True
    ).select_related("user")

    deactivated_count = 0

    for student_details in graduated_students:
        student = student_details.user
        student.is_active = False
        student.save(update_fields=["is_active"])
        deactivated_count += 1

    return deactivated_count