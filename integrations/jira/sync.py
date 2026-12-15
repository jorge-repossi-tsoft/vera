"""Compatibilidad: el motor Jira vive en el plugin reusable."""

from plugins.jira_sync.sync import *  # noqa: F401,F403

if __name__ == "__main__":
    from plugins.jira_sync.sync import main

    raise SystemExit(main())
