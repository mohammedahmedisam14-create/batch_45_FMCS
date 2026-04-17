from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db import transaction as db_transaction
from django.utils import timezone


# حساب الأسهم والخصم بناءً على إجمالي المدفوعات
def calculate_shares_and_discount(total_paid: Decimal) -> tuple[int, Decimal]:
    shares = int(total_paid // Decimal("100"))
    if shares >= 10:
        discount = Decimal("0.10")
    elif shares >= 5:
        discount = Decimal("0.05")
    else:
        discount = Decimal("0.00")
    return shares, discount


# بيانات الطالب المالية + ربطه بمستخدم Django لتسجيل الدخول
class Student(models.Model):
    # user.username = student_id
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    name = models.CharField(max_length=100)
    student_id = models.CharField(max_length=20, unique=True)
    bio = models.TextField(blank=True)
    avatar = models.ImageField(upload_to="profiles/avatars/", blank=True, null=True)
    cover = models.ImageField(upload_to="profiles/covers/", blank=True, null=True)
    total_paid = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    shares = models.PositiveIntegerField(default=0)
    discount = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.name} ({self.student_id})"


# عملية دفع: تكون Pending حتى يعتمدها الأدمن مع إيصال صورة
class Transaction(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="transactions")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    date = models.DateTimeField(default=timezone.now)
    approved = models.BooleanField(default=False)
    receipt = models.ImageField(upload_to="receipts/", blank=True, null=True)

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        status = "approved" if self.approved else "pending"
        return f"{self.student.student_id} - {self.amount} - {status}"

    def save(self, *args, **kwargs):
        # لا نعيد حساب إجمالي الطالب إلا عند التحول من Pending إلى Approved
        old_approved = False
        if self.pk:
            old_approved = (
                Transaction.objects.filter(pk=self.pk).values_list("approved", flat=True).first() or False
            )

        super().save(*args, **kwargs)

        if not old_approved and self.approved:
            with db_transaction.atomic():
                # تحديث إجمالي الطالب بأمان (Lock) ثم إعادة حساب الأسهم/الخصم
                student = Student.objects.select_for_update().get(pk=self.student_id)
                student.total_paid = (student.total_paid or Decimal("0.00")) + (self.amount or Decimal("0.00"))
                student.shares, student.discount = calculate_shares_and_discount(student.total_paid)
                student.save(update_fields=["total_paid", "shares", "discount"])
            Notification = self.__class__._meta.apps.get_model("accounts", "Notification")
            Notification.objects.create(
                recipient=student.user,
                actor=None,
                verb=f"تم اعتماد عملية بمبلغ {self.amount}",
            )


# منشور داخل الـFeed (يشبه فيسبوك) يمكن أن ينشره طالب أو الإدارة
class Post(models.Model):
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="posts")
    body = models.TextField()
    pinned = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-pinned", "-created_at"]

    def __str__(self):
        return f"Post({self.id})"


# تعليق على منشور
class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="comments")
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"Comment({self.id})"


# إعجاب على منشور (User + Post فريد)
class Like(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="likes")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="likes")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["post", "user"], name="unique_post_like"),
        ]

    def __str__(self):
        return f"Like({self.post_id}, {self.user_id})"


# إشعار داخل المنصة (تحديثات مالية/تفاعلات/إعلانات)
class Notification(models.Model):
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="notifications_sent",
        blank=True,
        null=True,
    )
    verb = models.CharField(max_length=120)
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="notifications", blank=True, null=True)
    comment = models.ForeignKey(Comment, on_delete=models.CASCADE, related_name="notifications", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Notification({self.id})"


# مقرر/مادة داخل الأرشيف الأكاديمي
class Course(models.Model):
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=50, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


# ملف/رابط داخل مقرر
class Resource(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="resources")
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to="resources/files/", blank=True, null=True)
    video_url = models.URLField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


# طلب مباشر من الطالب للإدارة (Ticket)
class Ticket(models.Model):
    STATUS_OPEN = "open"
    STATUS_IN_PROGRESS = "in_progress"
    STATUS_DONE = "done"
    STATUS_CHOICES = [
        (STATUS_OPEN, "Open"),
        (STATUS_IN_PROGRESS, "In Progress"),
        (STATUS_DONE, "Done"),
    ]

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tickets")
    subject = models.CharField(max_length=200)
    body = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_OPEN)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Ticket({self.id})"
