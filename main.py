"""Application entry point for the temp mail desktop app."""

from __future__ import annotations

import logging
import sys

from PySide6.QtWidgets import QApplication

from database import initialize_database
from email_client import EmailClient
from gui import MainWindow


def configure_logging() -> None:
    """Configure application logging."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )


def main() -> None:
    """Start the desktop application."""
    configure_logging()
    initialize_database()

    app = QApplication(sys.argv)
    email_client = EmailClient()
    window = MainWindow(email_client)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()