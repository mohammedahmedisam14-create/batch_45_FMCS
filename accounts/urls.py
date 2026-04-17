from django.urls import path
from . import views

urlpatterns = [
    path("", views.home_view, name="home"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("feed/", views.feed_view, name="feed"),
    path("posts/<int:post_id>/like/", views.post_like_toggle_view, name="post_like"),
    path("posts/<int:post_id>/comment/", views.post_comment_add_view, name="post_comment"),
    path("notifications/", views.notifications_view, name="notifications"),
    path("profile/", views.profile_view, name="profile"),
    path("profile/edit/", views.profile_edit_view, name="profile_edit"),
    path("tickets/", views.tickets_view, name="tickets"),
    path("tickets/new/", views.ticket_create_view, name="ticket_create"),
    path("archive/", views.archive_view, name="archive"),
    path("archive/<int:course_id>/", views.course_detail_view, name="course_detail"),
    path("dashboard/", views.dashboard_view, name="dashboard"),
    path("upload/", views.upload_receipt_view, name="upload_receipt"),
]
