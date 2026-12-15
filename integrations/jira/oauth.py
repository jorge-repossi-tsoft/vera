"""Compatibilidad: OAuth Jira vive en el plugin reusable."""

from plugins.jira_sync.oauth import *  # noqa: F401,F403

if __name__ == "__main__":
    from plugins.jira_sync.oauth import main

    raise SystemExit(main())
