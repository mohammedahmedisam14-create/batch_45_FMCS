from django.contrib import admin
from .models import Comment, Course, Like, Notification, Post, Resource, Student, Ticket, Transaction

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("student_id", "name", "total_paid", "shares", "discount", "created_at")
    search_fields = ("student_id", "name")


@admin.action(description="Approve selected transactions")
def approve_transactions(modeladmin, request, queryset):
    for txn in queryset.select_related("student"):
        if not txn.approved:
            txn.approved = True
            txn.save()


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("student", "amount", "date", "approved")
    list_filter = ("approved", "date")
    search_fields = ("student__student_id", "student__name")
    actions = [approve_transactions]


@admin.action(description="Pin selected posts")
def pin_posts(modeladmin, request, queryset):
    queryset.update(pinned=True)


@admin.action(description="Unpin selected posts")
def unpin_posts(modeladmin, request, queryset):
    queryset.update(pinned=False)


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ("id", "author", "pinned", "created_at")
    list_filter = ("pinned", "created_at")
    search_fields = ("body", "author__username")
    actions = [pin_posts, unpin_posts]


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("id", "post", "author", "created_at")
    list_filter = ("created_at",)
    search_fields = ("body", "author__username")


@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    list_display = ("id", "post", "user", "created_at")
    list_filter = ("created_at",)
    search_fields = ("user__username",)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("id", "recipient", "verb", "read", "created_at")
    list_filter = ("read", "created_at")
    search_fields = ("recipient__username", "verb")


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "created_at")
    search_fields = ("name", "code")


@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "created_by", "created_at")
    list_filter = ("course", "created_at")
    search_fields = ("title",)


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("id", "created_by", "subject", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("subject", "created_by__username")
