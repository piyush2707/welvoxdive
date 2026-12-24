"""Official desktop launcher for WelvoxDive."""

from __future__ import annotations

import logging
import sys

from welvoxdive.desktop_popup import DesktopPopup


def main() -> int:
    """Launch the WelvoxDive desktop application."""

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    logger = logging.getLogger("WelvoxDive")
    application = None

    logger.info("Starting WelvoxDive Desktop")

    try:
        application = DesktopPopup()
        application.start()

        return 0

    except KeyboardInterrupt:
        logger.info("WelvoxDive stopped by user")
        return 0

    except Exception:
        logger.exception("WelvoxDive failed to start")
        return 1

    finally:
        if application is not None:
            try:
                application.close()
            except Exception:
                logger.exception("Cleanup failed")


if __name__ == "__main__":
    sys.exit(main())
