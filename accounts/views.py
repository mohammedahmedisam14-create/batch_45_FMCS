from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.db.models import Count, Exists, OuterRef
from django.shortcuts import get_object_or_404, render, redirect

from .forms import LoginForm, PostForm, ProfileForm, ReceiptUploadForm, TicketForm
from .models import Comment, Course, Like, Notification, Post, Resource, Student, Ticket, Transaction


# تحويل الأرقام العربية/الهندية إلى أرقام إنجليزية (لتوحيد student_id)
def _normalize_digits(value: str) -> str:
    if value is None:
        return ""
    translation = str.maketrans(
        "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
        "01234567890123456789",
    )
    return str(value).translate(translation)


# الحصول على ملف الطالب من المستخدم الحالي (أو None إذا لا يوجد)
def _get_student(request):
    try:
        return request.user.student_profile
    except Exception:
        return None


def _notify(*, recipient, actor, verb, post=None, comment=None):
    if not recipient or not recipient.is_authenticated:
        return
    if actor and recipient == actor:
        return
    Notification.objects.create(recipient=recipient, actor=actor, verb=verb, post=post, comment=comment)


def home_view(request):
    if request.user.is_authenticated:
        return redirect("feed")
    return redirect("login")


# تسجيل الدخول: username/password = student_id
def login_view(request):
    if request.user.is_authenticated:
        return redirect("feed")

    error = None
    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        student_id = _normalize_digits(form.cleaned_data["student_id"]).strip()
        password = _normalize_digits(form.cleaned_data["password"]).strip()
        user = authenticate(request, username=student_id, password=password)
        if not user:
            error = "بيانات الدخول غير صحيحة."
        else:
            login(request, user)
            return redirect("feed")

    return render(request, "accounts/login.html", {"form": form, "error": error})


# تسجيل الخروج
def logout_view(request):
    logout(request)
    return redirect("login")


@login_required
def feed_view(request):
    post_likes = Like.objects.filter(post_id=OuterRef("pk"), user=request.user)
    qs = (
        Post.objects.select_related("author")
        .annotate(likes_count=Count("likes", distinct=True))
        .annotate(comments_count=Count("comments", distinct=True))
        .annotate(is_liked=Exists(post_likes))
    )
    form = PostForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        if request.user.is_staff:
            recipients = Student.objects.exclude(user=request.user).values_list("user", flat=True)
            Notification.objects.bulk_create(
                [Notification(recipient_id=uid, actor=request.user, verb="إعلان جديد من الإدارة", post=post) for uid in recipients]
            )
        return redirect("feed")

    return render(request, "accounts/feed.html", {"posts": qs, "form": form})


@login_required
def post_like_toggle_view(request, post_id: int):
    post = get_object_or_404(Post, pk=post_id)
    like, created = Like.objects.get_or_create(post=post, user=request.user)
    if not created:
        like.delete()
    else:
        _notify(recipient=post.author, actor=request.user, verb="أعجب بمنشورك", post=post)
    return redirect("feed")


@login_required
def post_comment_add_view(request, post_id: int):
    post = get_object_or_404(Post, pk=post_id)
    body = (request.POST.get("body") or "").strip()
    if body:
        comment = Comment.objects.create(post=post, author=request.user, body=body)
        _notify(recipient=post.author, actor=request.user, verb="علّق على منشورك", post=post, comment=comment)
    return redirect("feed")


@login_required
def notifications_view(request):
    notifications = Notification.objects.filter(recipient=request.user).select_related("actor", "post", "comment")
    if request.method == "POST":
        Notification.objects.filter(recipient=request.user, read=False).update(read=True)
        return redirect("notifications")
    return render(request, "accounts/notifications.html", {"notifications": notifications})


@login_required
def profile_view(request):
    student = _get_student(request)
    if not student:
        logout(request)
        return redirect("login")

    my_posts = Post.objects.filter(author=request.user).annotate(likes_count=Count("likes", distinct=True))
    return render(request, "accounts/profile.html", {"student": student, "my_posts": my_posts})


@login_required
def profile_edit_view(request):
    student = _get_student(request)
    if not student:
        logout(request)
        return redirect("login")

    form = ProfileForm(request.POST or None, request.FILES or None, instance=student)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("profile")
    return render(request, "accounts/profile_edit.html", {"form": form})


@login_required
def tickets_view(request):
    qs = Ticket.objects.filter(created_by=request.user)
    return render(request, "accounts/tickets.html", {"tickets": qs})


@login_required
def ticket_create_view(request):
    form = TicketForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        ticket = form.save(commit=False)
        ticket.created_by = request.user
        ticket.save()
        User = get_user_model()
        recipients = User.objects.filter(is_staff=True).values_list("id", flat=True)
        Notification.objects.bulk_create([Notification(recipient_id=uid, actor=request.user, verb="طلب جديد") for uid in recipients])
        return redirect("tickets")
    return render(request, "accounts/ticket_create.html", {"form": form})


@login_required
def archive_view(request):
    courses = Course.objects.all().annotate(resources_count=Count("resources"))
    return render(request, "accounts/archive.html", {"courses": courses})


@login_required
def course_detail_view(request, course_id: int):
    course = get_object_or_404(Course, pk=course_id)
    resources = Resource.objects.filter(course=course).select_related("created_by")
    return render(request, "accounts/course_detail.html", {"course": course, "resources": resources})


# لوحة الطالب: الرصيد/الأسهم/الخصم/العمليات
@login_required
def dashboard_view(request):
    student = _get_student(request)
    if not student:
        logout(request)
        return redirect("login")

    transactions = Transaction.objects.filter(student=student).order_by("-date")
    return render(request, "accounts/dashboard.html", {"student": student, "transactions": transactions})


# رفع إيصال: إنشاء عملية جديدة بحالة Pending (approved=False)
@login_required
def upload_receipt_view(request):
    student = _get_student(request)
    if not student:
        logout(request)
        return redirect("login")

    form = ReceiptUploadForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        txn = form.save(commit=False)
        txn.student = student
        txn.approved = False
        txn.save()
        User = get_user_model()
        recipients = User.objects.filter(is_staff=True).values_list("id", flat=True)
        Notification.objects.bulk_create(
            [
                Notification(
                    recipient_id=uid,
                    actor=request.user,
                    verb=f"عملية جديدة قيد المراجعة ({txn.amount})",
                )
                for uid in recipients
            ]
        )
        return redirect("dashboard")

    return render(request, "accounts/upload_receipt.html", {"form": form})
