from django.apps import AppConfig


class ApiConfig(AppConfig):
    name = "api"

    def ready(self):
        # Registers the authentication scheme with the schema generator. Import
        # for the side effect: without it the generated contract describes no
        # way to send a token, and a client generated from it cannot
        # authenticate at all. `--fail-on-warn` is what catches that.
        from api import schema  # noqa: F401
