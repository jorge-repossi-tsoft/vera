"""Compatibilidad: la configuración Jira vive en el plugin reusable."""

import sys

from plugins.jira_sync import config as _legacy

sys.modules[__name__] = _legacy
