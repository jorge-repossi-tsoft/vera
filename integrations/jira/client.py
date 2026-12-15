"""Compatibilidad: el cliente Jira vive en el plugin reusable."""

import sys

from plugins.jira_sync import client as _legacy

sys.modules[__name__] = _legacy
