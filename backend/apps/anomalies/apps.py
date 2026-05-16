from django.apps import AppConfig


class AnomaliesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.anomalies'
    label = 'anomalies'

    def ready(self) -> None:
        # Subscribe to telemetry events for per-event anomaly detection.
        from apps.anomalies import signals  # noqa: F401
