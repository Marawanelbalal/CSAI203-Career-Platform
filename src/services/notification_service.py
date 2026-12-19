from src.repositories import notifications


class NotificationService:
    notify = staticmethod(notifications.notify)
