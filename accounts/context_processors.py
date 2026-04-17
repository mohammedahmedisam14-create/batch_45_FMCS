from accounts.models import Notification, Student


def app_context(request):
    if not request.user.is_authenticated:
        return {"current_student": None, "unread_notifications": 0}

    try:
        current_student = request.user.student_profile
    except Exception:
        current_student = None

    unread_notifications = Notification.objects.filter(recipient=request.user, read=False).count()
    return {"current_student": current_student, "unread_notifications": unread_notifications}
