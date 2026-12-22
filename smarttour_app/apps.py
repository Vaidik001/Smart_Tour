from django.apps import AppConfig


class SmarttourAppConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'smarttour_app'
    verbose_name = 'SmartTour'

    def ready(self):
        import smarttour_app.signals  # noqa: F401
