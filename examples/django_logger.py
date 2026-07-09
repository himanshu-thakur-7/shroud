"""Example: hook Shroud into Django's LOGGING config.

Every log record's ``msg`` and ``args`` are scrubbed via the local Tier-1
patterns before hitting stdout / your log shipper. For production traffic
we recommend swapping to the hosted client (see ``docs/sdk-python.md``).
"""

# Add this to your Django settings.py:

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "shroud": {
            "()": "shroud.integrations.logging.ShroudFilter",
            "mode": "redact",
            "skip_types": ["AMOUNT"],   # keep monetary values for audit
        },
    },
    "formatters": {
        "verbose": {
            "format": "{asctime} {levelname} {name} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "filters": ["shroud"],
            "formatter": "verbose",
        },
    },
    "loggers": {
        "": {"handlers": ["console"], "level": "INFO"},
        "django.request": {"handlers": ["console"], "level": "WARNING",
                            "propagate": False},
    },
}
