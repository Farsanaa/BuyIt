"""Keep Django's PBKDF2 work factor consistent across supported development installs."""
from django.contrib.auth.hashers import PBKDF2PasswordHasher


class SharedPBKDF2(PBKDF2PasswordHasher):
    iterations = max(1_500_000, PBKDF2PasswordHasher.iterations)
