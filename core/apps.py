from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'
    verbose_name = 'Recruitment Core'
    
    def ready(self):
        """Initialize the app when Django starts"""
        # Import any signals or startup code here if needed
        pass
