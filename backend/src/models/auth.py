from enum import StrEnum

class UserRole(StrEnum):
    TEACHER = "TEACHER"
    ADMIN   = "ADMIN"
    STUDENT = "STUDENT"