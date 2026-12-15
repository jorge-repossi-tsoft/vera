"""Compatibilidad: OAuth Jira vive en el plugin reusable."""

import sys

from plugins.jira_sync import oauth as _legacy

sys.modules[__name__] = _legacy

if __name__ == "__main__":
    from plugins.jira_sync.oauth import main

    raise SystemExit(main())
