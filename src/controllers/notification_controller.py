"""In-app notification inbox and read-state routes (FR-11)."""

from flask import Blueprint, flash, redirect, url_for
from flask.views import MethodView

from src.controllers.base_controller import BaseController
from src.models.notification import Notification

bp = Blueprint("notifications", __name__, url_prefix="/notifications")


class InboxController(BaseController, MethodView):
    def get(self):
        user = self.requireLogin()
        return self.render("notification/notifications.html", {
            "notifications": Notification.inbox(user["id"]),
            "unread": Notification.unread_count(user["id"]),
        })


class ReadNotificationController(BaseController, MethodView):
    def post(self, notification_id: int):
        user = self.requireLogin()
        self.requireCsrf()
        if not Notification.mark_read(user["id"], notification_id):
            flash("That notification is not in your inbox.", "error")
        return redirect(url_for("notifications.inbox"), code=303)


class ReadAllNotificationsController(BaseController, MethodView):
    def post(self):
        user = self.requireLogin()
        self.requireCsrf()
        changed = Notification.mark_all_read(user["id"])
        flash(
            f"Marked {changed} notification{'s' if changed != 1 else ''} as read.",
            "success",
        )
        return redirect(url_for("notifications.inbox"), code=303)


bp.add_url_rule("", view_func=InboxController.as_view("inbox"))
bp.add_url_rule(
    "/<int:notification_id>/read", view_func=ReadNotificationController.as_view("read"), methods=["POST"]
)
bp.add_url_rule("/read-all", view_func=ReadAllNotificationsController.as_view("read_all"), methods=["POST"])
