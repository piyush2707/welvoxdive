"""
WelvoxDive desktop application entry point.
Used by the Windows and macOS packaging process.
"""

import sys

from welvoxdive.launcher import main


if __name__ == "__main__":
    sys.exit(main())
