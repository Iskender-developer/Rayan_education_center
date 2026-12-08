
import re
import uuid
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import (
    FileExtensionValidator,
    MinValueValidator,
)
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.utils.text import slugify


MAX_PDF_SIZE_MB = 25
MAX_THUMBNAIL_SIZE_MB = 5

STAFF_ROLES = ("STAFF", "SUPERADMIN")


def _random_path(folder, filename):
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    ext = re.sub(r"[^a-z0-9]", "", ext)[:5]

    return f"{folder}/{uuid.uuid4().hex}" + (
        f".{ext}" if ext else ""
    )


def thumbnail_upload_to(instance, filename):
    return _random_path("course_thumbnails", filename)


def material_upload_to(instance, filename):
    return _random_path("lesson_materials", filename)


def validate_pdf_size(file):
    if file.size > MAX_PDF_SIZE_MB * 1024 * 1024:
        raise ValidationError(
            f"PDF must not exceed {MAX_PDF_SIZE_MB} MB."
        )


def validate_pdf_magic(file):
    position = file.tell()
    header = file.read(5)
    file.seek(position)

    if header != b"%PDF-":
        raise ValidationError("The uploaded file is not a valid PDF.")


def validate_thumbnail_size(file):
    if file.size > MAX_THUMBNAIL_SIZE_MB * 1024 * 1024:
        raise ValidationError(
            f"Thumbnail must not exceed {MAX_THUMBNAIL_SIZE_MB} MB."
        )



class Course(models.Model):

    class CourseType(models.TextChoices):
        FREE = "free", "Free"
        PAID = "paid", "Paid"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"

    title = models.CharField(max_length=200)

    slug = models.SlugField(
        max_length=220,
        unique=True,
        allow_unicode=False,
    )

    short_description = models.CharField(max_length=300)

    full_description = models.TextField()

    thumbnail = models.ImageField(
        upload_to=thumbnail_upload_to,
        blank=True,
        validators=[
            FileExtensionValidator(["jpg", "jpeg", "png", "webp"]),
            validate_thumbnail_size,
        ],
    )

    course_type = models.CharField(
        max_length=10,
        choices=CourseType.choices,
        default=CourseType.FREE,
    )

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[
            MinValueValidator(Decimal("0.00"))
        ],
    )

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_courses",
        limit_choices_to={"role__in": STAFF_ROLES},
        editable=False,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(course_type="free", price=0)
                    | Q(course_type="paid", price__gt=0)
                ),
                name="course_price_matches_type",
            ),
            models.CheckConstraint(
                condition=(
                    Q(course_type__in=["free", "paid"])
                    & Q(status__in=["draft", "published"])
                ),
                name="course_valid_choices",
            ),
        ]

    def __str__(self):
        return self.title

    @property
    def is_free(self):
        return self.course_type == self.CourseType.FREE

    @property
    def is_published(self):
        return self.status == self.Status.PUBLISHED

    def clean(self):
        super().clean()

        if self.is_free and self.price != Decimal("0.00"):
            raise ValidationError({
                "price": "Free courses must have a price of 0."
            })

        if not self.is_free and self.price <= 0:
            raise ValidationError({
                "price": "Paid courses must have a price above 0."
            })

        if (
            self.created_by_id
            and self.created_by.role not in STAFF_ROLES
        ):
            raise ValidationError({
                "created_by": "The creator must be a staff member."
            })

    def generate_unique_slug(self):
        base = slugify(self.title) or "course"
        base = base[:200]

        slug = base
        number = 2

        while Course.objects.filter(slug=slug).exclude(pk=self.pk).exists():
            suffix = f"-{number}"
            slug = f"{base[:220 - len(suffix)]}{suffix}"
            number += 1

        return slug

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self.generate_unique_slug()

        if self.is_free:
            self.price = Decimal("0.00")

        self.full_clean()
        super().save(*args, **kwargs)



class Lesson(models.Model):

    class VideoProvider(models.TextChoices):
        NONE = "", "No video"
        YOUTUBE = "youtube", "YouTube"
        VIMEO = "vimeo", "Vimeo"
        BUNNY = "bunny", "Bunny Stream"
        CLOUDFLARE = "cloudflare", "Cloudflare Stream"

    VIDEO_REF_PATTERNS = {
        "youtube": re.compile(r"^[A-Za-z0-9_-]{11}$"),
        "vimeo": re.compile(r"^\d{5,12}$"),
        "bunny": re.compile(r"^[0-9a-fA-F-]{36}$"),
        "cloudflare": re.compile(r"^[0-9a-fA-F]{32}$"),
    }

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="lessons",
    )

    title = models.CharField(max_length=200)

    description = models.TextField(blank=True)

    video_provider = models.CharField(
        max_length=20,
        choices=VideoProvider.choices,
        blank=True,
        default="",
    )

    video_reference = models.CharField(
        max_length=64,
        blank=True,
    )

    text_content = models.TextField(blank=True)

    position = models.PositiveIntegerField(default=0)

    is_published = models.BooleanField(
        default=False,
        db_index=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["position", "id"]

        constraints = [
            models.UniqueConstraint(
                fields=["course", "position"],
                name="unique_lesson_position_per_course",
            ),
        ]

    def __str__(self):
        return f"{self.course.title} - {self.title}"

    def clean(self):
        super().clean()

        provider = self.video_provider
        reference = self.video_reference.strip()

        if provider and not reference:
            raise ValidationError({
                "video_reference": "A video ID is required."
            })

        if reference and not provider:
            raise ValidationError({
                "video_provider": "Select a video provider."
            })

        if provider:
            pattern = self.VIDEO_REF_PATTERNS.get(provider)

            if pattern is None or not pattern.fullmatch(reference):
                raise ValidationError({
                    "video_reference": "Invalid video ID for this provider."
                })

        self.video_reference = reference

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)



class LessonMaterial(models.Model):

    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name="materials",
    )

    title = models.CharField(max_length=200)

    file = models.FileField(
        upload_to=material_upload_to,
        validators=[
            FileExtensionValidator(["pdf"]),
            validate_pdf_size,
            validate_pdf_magic,
        ],
    )

    position = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["position", "id"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)



class Enrollment(models.Model):

    class AccessSource(models.TextChoices):
        FREE = "free", "Free enrollment"
        PURCHASE = "purchase", "Verified purchase"
        STAFF_GRANT = "staff_grant", "Staff grant"

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="enrollments",
        limit_choices_to={"role": "STUDENT"},
    )

    course = models.ForeignKey(
        Course,
        on_delete=models.PROTECT,
        related_name="enrollments",
    )

    enrolled_at = models.DateTimeField(
        default=timezone.now,
        editable=False,
    )

    access_source = models.CharField(
        max_length=20,
        choices=AccessSource.choices,
    )

    payment_reference = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        unique=True,
    )

    granted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="granted_enrollments",
        limit_choices_to={"role__in": STAFF_ROLES},
    )

    is_active = models.BooleanField(
        default=True,
        db_index=True,
    )

    revoked_at = models.DateTimeField(
        null=True,
        blank=True,
        editable=False,
    )

    revoked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="revoked_enrollments",
        limit_choices_to={"role__in": STAFF_ROLES},
        editable=False,
    )

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-enrolled_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["student", "course"],
                name="unique_enrollment_per_student",
            ),

            models.CheckConstraint(
                condition=Q(
                    access_source__in=[
                        "free",
                        "purchase",
                        "staff_grant",
                    ]
                ),
                name="enrollment_valid_source",
            ),

            models.CheckConstraint(
                condition=(
                    ~Q(access_source="purchase")
                    | (
                        Q(payment_reference__isnull=False)
                        & ~Q(payment_reference="")
                        & Q(granted_by__isnull=True)
                    )
                ),
                name="purchase_requires_payment_reference",
            ),

            models.CheckConstraint(
                condition=(
                    ~Q(access_source="staff_grant")
                    | (
                        Q(granted_by__isnull=False)
                        & Q(payment_reference__isnull=True)
                    )
                ),
                name="grant_requires_granted_by",
            ),

            models.CheckConstraint(
                condition=(
                    ~Q(access_source="free")
                    | (
                        Q(granted_by__isnull=True)
                        & Q(payment_reference__isnull=True)
                    )
                ),
                name="free_enrollment_has_no_payment_or_grant",
            ),

            models.CheckConstraint(
                condition=(
                    Q(is_active=True, revoked_at__isnull=True)
                    | Q(is_active=False, revoked_at__isnull=False)
                ),
                name="revocation_state_consistent",
            ),
        ]

    def __str__(self):
        return (
            f"{self.student.username} - "
            f"{self.course.title} ({self.access_source})"
        )

    def clean(self):
        super().clean()

        # Normalize empty payment references to NULL.
        if self.payment_reference is not None:
            self.payment_reference = (
                self.payment_reference.strip() or None
            )

        if self.student_id and self.student.role != "STUDENT":
            raise ValidationError({
                "student": "Only students can enroll in courses."
            })

        if self.course_id:
            if (
                self.access_source == self.AccessSource.FREE
                and not self.course.is_free
            ):
                raise ValidationError(
                    "Paid courses cannot use free enrollment."
                )

            if (
                self.access_source == self.AccessSource.PURCHASE
                and self.course.is_free
            ):
                raise ValidationError(
                    "Free courses cannot be purchased."
                )

            if (
                self.pk is None
                and not self.course.is_published
            ):
                raise ValidationError(
                    "Students cannot enroll in unpublished courses."
                )

        if self.access_source == self.AccessSource.PURCHASE:
            if not self.payment_reference:
                raise ValidationError({
                    "payment_reference": (
                        "A verified purchase requires a payment reference."
                    )
                })

            if self.granted_by_id:
                raise ValidationError(
                    "A purchase cannot also be a staff grant."
                )

        if self.access_source == self.AccessSource.STAFF_GRANT:
            if not self.granted_by_id:
                raise ValidationError({
                    "granted_by": "Select the staff member granting access."
                })

            if self.granted_by.role not in STAFF_ROLES:
                raise ValidationError({
                    "granted_by": "Only staff can grant course access."
                })

            if self.payment_reference:
                raise ValidationError(
                    "A staff grant must not have a payment reference."
                )

        if self.access_source == self.AccessSource.FREE:
            if self.payment_reference or self.granted_by_id:
                raise ValidationError(
                    "Free enrollment cannot have a payment or staff grant."
                )

        if self.revoked_by_id and self.revoked_by.role not in STAFF_ROLES:
            raise ValidationError({
                "revoked_by": "Only staff can revoke enrollment access."
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


    def revoke(self, by=None):
        self.is_active = False
        self.revoked_at = timezone.now()
        self.revoked_by = by

        self.save(
            update_fields=[
                "is_active",
                "revoked_at",
                "revoked_by",
                "updated_at",
            ]
        )

    def restore(self):
        self.is_active = True
        self.revoked_at = None
        self.revoked_by = None

        self.save(
            update_fields=[
                "is_active",
                "revoked_at",
                "revoked_by",
                "updated_at",
            ]
        )

    @classmethod
    def has_access(cls, user, course):
        if not getattr(user, "is_authenticated", False):
            return False

        if getattr(user, "role", None) != "STUDENT":
            return False

        return cls.objects.filter(
            student=user,
            course=course,
            is_active=True,
        ).exists()
