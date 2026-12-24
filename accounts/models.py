
from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager


# 1. Custom User Manager
class UserManager(BaseUserManager):

    def create_user(
        self,
        user_id,
        contact,
        full_name,
        user_type,
        password=None,
        **extra_fields
    ):

        if not user_id:
            raise ValueError("User ID is required")

        if not contact:
            raise ValueError("Email or phone number is required")

        if not full_name:
            raise ValueError("Full name is required")

        if not password:
            raise ValueError("Password is required")

        if user_type not in ["student", "teacher", "staff"]:
            raise ValueError("Invalid user category")

        user = self.model(
            user_id=user_id.strip(),
            contact=contact.strip(),
            full_name=full_name.strip(),
            user_type=user_type,
            **extra_fields
        )

        user.set_password(password)
        user.save(using=self._db)

        return user

    def create_superuser(
        self,
        user_id,
        contact,
        full_name,
        user_type="staff",
        password=None,
        **extra_fields
    ):

        if user_type != "staff":
            raise ValueError("Superuser must have user_type='staff'")

        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True")

        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True")

        return self.create_user(
            user_id=user_id,
            contact=contact,
            full_name=full_name,
            user_type=user_type,
            password=password,
            **extra_fields
        )


# 2. Custom User Model
class User(AbstractUser):

    USER_TYPE_CHOICES = [
        ("student", "Student"),
        ("teacher", "Teacher"),
        ("staff", "Staff"),
    ]

    username = None

    user_id = models.CharField(
        max_length=50,
        unique=True
    )

    full_name = models.CharField(
        max_length=150
    )

    contact = models.CharField(
        max_length=255,
        unique=True
    )

    user_type = models.CharField(
        max_length=10,
        choices=USER_TYPE_CHOICES
    )

    objects = UserManager()

    USERNAME_FIELD = "user_id"

    REQUIRED_FIELDS = [
        "full_name",
        "contact",
        "user_type"
    ]

    def __str__(self):
        return f"{self.full_name} ({self.user_id})"


# 3. Student Details Model
class StudentDetails(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="student_details"
    )

    date_of_birth = models.DateField()

    department = models.CharField(
        max_length=100
    )

    class_name = models.CharField(
        max_length=50
    )

    expected_graduation_date = models.DateField()

    def __str__(self):
        return f"{self.user.full_name} - Student"


# 4. Teacher Details Model
class TeacherDetails(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="teacher_details"
    )

    date_of_birth = models.DateField()

    department = models.CharField(
        max_length=100
    )

    def __str__(self):
        return f"{self.user.full_name} - Teacher"


# 5. Staff Details Model
class StaffDetails(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="staff_details"
    )

    date_of_birth = models.DateField()

    def __str__(self):
        return f"{self.user.full_name} - Staff"
