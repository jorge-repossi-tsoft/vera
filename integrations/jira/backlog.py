"""Compatibilidad: el parser GRAPH vive en el plugin reusable."""

import sys

from plugins.jira_sync import backlog as _legacy

sys.modules[__name__] = _legacy
