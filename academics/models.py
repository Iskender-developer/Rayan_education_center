
from django.conf import settings
from django.db import models


class Group(models.Model):
    name = models.CharField(max_length=50)

    def __str__(self):
        return self.name


class GroupMembership(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="group_memberships"
    )

    group = models.ForeignKey(
        Group,
        on_delete=models.CASCADE,
        related_name="memberships"
    )

    joined_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student", "group"],
                name="unique_student_group",
            )
        ]

    def save(self, *args, **kwargs):
        if self.student.role != "STUDENT":
            raise ValueError("Only students can join groups.")

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student.username} - {self.group.name}"
