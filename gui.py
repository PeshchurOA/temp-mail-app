"""Qt GUI for the temp mail desktop app."""

from __future__ import annotations

import logging
from collections.abc import Callable

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QClipboard
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from database import MessageRow, get_accounts, get_messages
from email_client import EmailClient

logger = logging.getLogger(__name__)

WINDOW_STYLE = """
QMainWindow {
    background-color: #2c3e50;
    color: #ecf0f1;
}
QPushButton {
    background-color: #34495e;
    color: #ecf0f1;
    border: none;
    padding: 10px;
    border-radius: 5px;
}
QPushButton:hover {
    background-color: #3d566e;
}
QListWidget {
    background-color: #34495e;
    color: #ecf0f1;
    border: none;
}
QTextEdit {
    background-color: #34495e;
    color: #ecf0f1;
    border: none;
}
QLineEdit {
    background-color: #34495e;
    color: #ecf0f1;
    border: 1px solid #3d566e;
    border-radius: 5px;
    padding: 5px;
}
"""


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self, email_client: EmailClient) -> None:
        super().__init__()
        self.email_client = email_client
        self.favorites_only = False

        self.setWindowTitle("Временная Почта")
        self.setGeometry(100, 100, 1000, 600)
        self.setStyleSheet(WINDOW_STYLE)

        self._setup_ui()
        self._connect_signals()
        self.load_accounts()

    def _setup_ui(self) -> None:
        """Build the main window layout."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)

        control_layout = QHBoxLayout()
        main_layout.addLayout(control_layout)

        self.add_account_button = QPushButton("Добавить Email")
        control_layout.addWidget(self.add_account_button)

        self.status_label = QLabel("Статус: Ожидание действий.")
        control_layout.addWidget(self.status_label)

        splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(splitter)

        splitter.addWidget(self._build_accounts_panel())
        splitter.addWidget(self._build_messages_panel())
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 3)

    def _build_accounts_panel(self) -> QWidget:
        """Create the accounts panel."""
        panel = QWidget()
        layout = QVBoxLayout()
        panel.setLayout(layout)

        self.accounts_list = QListWidget()
        self.accounts_list.setContextMenuPolicy(Qt.CustomContextMenu)
        layout.addWidget(self.accounts_list)

        self.delete_account_button = QPushButton("Удалить Аккаунт")
        layout.addWidget(self.delete_account_button)

        return panel

    def _build_messages_panel(self) -> QWidget:
        """Create the messages panel."""
        panel = QWidget()
        layout = QVBoxLayout()
        panel.setLayout(layout)

        filter_layout = QHBoxLayout()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск сообщений...")
        filter_layout.addWidget(self.search_input)

        self.filter_favorites_button = QPushButton("Показать Избранные")
        self.filter_favorites_button.setCheckable(True)
        filter_layout.addWidget(self.filter_favorites_button)

        layout.addLayout(filter_layout)

        self.messages_list = QListWidget()
        self.messages_list.setContextMenuPolicy(Qt.CustomContextMenu)
        layout.addWidget(self.messages_list)

        message_buttons_layout = QHBoxLayout()

        self.delete_message_button = QPushButton("Удалить Сообщение")
        message_buttons_layout.addWidget(self.delete_message_button)

        self.toggle_favorite_button = QPushButton("Добавить в Избранное")
        self.toggle_favorite_button.setCheckable(True)
        message_buttons_layout.addWidget(self.toggle_favorite_button)

        layout.addLayout(message_buttons_layout)

        self.message_display = QTextEdit()
        self.message_display.setReadOnly(True)
        layout.addWidget(self.message_display)

        return panel

    def _connect_signals(self) -> None:
        """Connect UI signals and client signals."""
        self.add_account_button.clicked.connect(self.add_account)
        self.delete_account_button.clicked.connect(self.delete_account)
        self.delete_message_button.clicked.connect(self.delete_message)
        self.toggle_favorite_button.clicked.connect(self.toggle_favorite)
        self.filter_favorites_button.clicked.connect(self.toggle_favorites_filter)
        self.search_input.textChanged.connect(self.filter_messages)

        self.accounts_list.itemClicked.connect(self.select_account)
        self.accounts_list.customContextMenuRequested.connect(
            self.show_accounts_context_menu
        )
        self.messages_list.itemClicked.connect(self.display_message)
        self.messages_list.customContextMenuRequested.connect(
            self.show_messages_context_menu
        )

        self.email_client.email_generated.connect(self.on_email_generated)
        self.email_client.message_received.connect(self.on_message_received)
        self.email_client.status_updated.connect(self.update_status)
        self.email_client.error_occurred.connect(self.show_error)

    def load_accounts(self) -> None:
        """Load saved accounts into the list."""
        self.accounts_list.clear()

        for account_id, email, _password in get_accounts():
            item = QListWidgetItem(email)
            item.setData(Qt.UserRole, account_id)
            self.accounts_list.addItem(item)
            self.email_client.start_fetching_loop(account_id)

    def add_account(self) -> None:
        """Request creation of a new temp mail account."""
        self.email_client.create_account()

    def on_email_generated(self, account_id: int, email: str, _password: str) -> None:
        """Handle a newly created email account."""
        item = QListWidgetItem(email)
        item.setData(Qt.UserRole, account_id)
        self.accounts_list.addItem(item)
        self.email_client.start_fetching_loop(account_id)

        self.status_label.setText(f"Статус: Аккаунт {email} успешно создан.")
        logger.info("Аккаунт %s добавлен в интерфейс.", email)

    def on_message_received(self, account_id: int, message: dict) -> None:
        """Add a newly received message to the visible list."""
        current_item = self.accounts_list.currentItem()
        if current_item is None or current_item.data(Qt.UserRole) != account_id:
            return

        from_address = message.get("from_address", "Unknown")
        subject = message.get("subject", "(Без темы)")
        favorite = bool(message.get("favorite", 0))
        message_id = message.get("message_id")

        if not message_id:
            return

        self.messages_list.insertItem(
            0,
            self._build_message_item(
                message_id=message_id,
                subject=subject,
                from_address=from_address,
                favorite=favorite,
            ),
        )

    def select_account(self, item: QListWidgetItem) -> None:
        """Display messages for the selected account."""
        account_id = item.data(Qt.UserRole)

        self.messages_list.clear()
        self.message_display.clear()
        self.toggle_favorite_button.setChecked(False)
        self.toggle_favorite_button.setText("Добавить в Избранное")

        self.filter_messages(self.search_input.text())
        self.email_client.start_fetching_loop(account_id)

    def display_message(self, item: QListWidgetItem) -> None:
        """Display the selected message contents."""
        message_id = item.data(Qt.UserRole)
        if not message_id:
            return

        message = self._find_selected_message(message_id)
        if message is None:
            return

        _, _, from_address, subject, created_at, text, favorite = message

        display_text = (
            f"От: {from_address}\n"
            f"Тема: {subject}\n"
            f"Дата: {created_at}\n\n"
            f"{text}"
        )
        self.message_display.setText(display_text)
        self.toggle_favorite_button.setChecked(bool(favorite))
        self.toggle_favorite_button.setText(
            "Удалить из Избранного" if favorite else "Добавить в Избранное"
        )

    def delete_account(self) -> None:
        """Delete the selected account."""
        selected_item = self.accounts_list.currentItem()
        if selected_item is None:
            QMessageBox.warning(
                self,
                "Предупреждение",
                "Выберите аккаунт для удаления.",
            )
            return

        account_id = selected_item.data(Qt.UserRole)
        email = selected_item.text()

        reply = QMessageBox.question(
            self,
            "Подтверждение",
            f"Вы уверены, что хотите удалить аккаунт {email}?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        self.email_client.delete_account(account_id)
        self.accounts_list.takeItem(self.accounts_list.row(selected_item))
        self.messages_list.clear()
        self.message_display.clear()
        self.status_label.setText(f"Статус: Аккаунт {email} удалён.")

    def delete_message(self) -> None:
        """Delete the selected message."""
        selected_item = self.messages_list.currentItem()
        if selected_item is None:
            QMessageBox.warning(
                self,
                "Предупреждение",
                "Выберите сообщение для удаления.",
            )
            return

        message_id = selected_item.data(Qt.UserRole)
        message_label = selected_item.text().replace(" ⭐", "")

        try:
            subject, from_address = message_label.split(" от ", 1)
        except ValueError:
            subject, from_address = message_label, "Unknown"

        reply = QMessageBox.question(
            self,
            "Подтверждение",
            (
                "Вы уверены, что хотите удалить сообщение "
                f"'{subject}' от {from_address}?"
            ),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        self.email_client.delete_message(message_id)
        self.messages_list.takeItem(self.messages_list.row(selected_item))
        self.message_display.clear()
        self.status_label.setText(f"Статус: Сообщение '{subject}' удалено.")

    def toggle_favorite(self) -> None:
        """Toggle favorite state for the selected message."""
        selected_item = self.messages_list.currentItem()
        if selected_item is None:
            QMessageBox.warning(self, "Предупреждение", "Выберите сообщение.")
            return

        message_id = selected_item.data(Qt.UserRole)
        if not message_id:
            QMessageBox.warning(
                self,
                "Предупреждение",
                "Не удалось найти сообщение.",
            )
            return

        current_favorite = selected_item.text().endswith(" ⭐")
        new_favorite = not current_favorite

        self.email_client.toggle_favorite(message_id, new_favorite)

        if new_favorite:
            selected_item.setText(f"{selected_item.text()} ⭐")
            self.toggle_favorite_button.setText("Удалить из Избранного")
        else:
            selected_item.setText(selected_item.text().replace(" ⭐", ""))
            self.toggle_favorite_button.setText("Добавить в Избранное")

        action_text = (
            "добавлено в избранное" if new_favorite else "удалено из избранного"
        )
        self.status_label.setText(f"Статус: Сообщение {action_text}.")

        if self.favorites_only and not new_favorite:
            self.messages_list.takeItem(self.messages_list.row(selected_item))
            self.message_display.clear()

    def filter_messages(self, text: str) -> None:
        """Filter messages for the selected account."""
        account_item = self.accounts_list.currentItem()
        if account_item is None:
            return

        account_id = account_item.data(Qt.UserRole)
        self.messages_list.clear()
        self.message_display.clear()

        normalized_text = text.lower().strip()

        for message in get_messages(account_id):
            (
                _db_id,
                message_id,
                from_address,
                subject,
                _created_at,
                text_content,
                favorite,
            ) = message

            if self.favorites_only and not favorite:
                continue

            haystack = f"{subject} {from_address} {text_content}".lower()
            if normalized_text and normalized_text not in haystack:
                continue

            self.messages_list.addItem(
                self._build_message_item(
                    message_id=message_id,
                    subject=subject,
                    from_address=from_address,
                    favorite=bool(favorite),
                )
            )

    def toggle_favorites_filter(self) -> None:
        """Toggle favorites-only filtering."""
        self.favorites_only = self.filter_favorites_button.isChecked()
        self.filter_favorites_button.setText(
            "Показывать Все" if self.favorites_only else "Показать Избранные"
        )
        self.filter_messages(self.search_input.text())

    def update_status(self, status: str) -> None:
        """Update the status label."""
        self.status_label.setText(f"Статус: {status}")

    def show_error(self, error_message: str) -> None:
        """Show an error dialog."""
        self.status_label.setText("Статус: Ошибка")
        QMessageBox.critical(self, "Ошибка", error_message)

    def show_accounts_context_menu(self, position: QPoint) -> None:
        """Show context menu for an account item."""
        item = self.accounts_list.itemAt(position)
        if item is None:
            return

        menu = QMenu()
        copy_action = menu.addAction("Копировать Email")
        action = menu.exec(self.accounts_list.viewport().mapToGlobal(position))
        if action != copy_action:
            return

        email = item.text()
        clipboard: QClipboard = QApplication.clipboard()
        clipboard.setText(email)
        self.status_label.setText(f"Статус: Email {email} скопирован в буфер обмена.")

    def show_messages_context_menu(self, position: QPoint) -> None:
        """Show context menu for a message item."""
        _ = position

    def _find_selected_message(self, message_id: str) -> MessageRow | None:
        """Find a message for the currently selected account."""
        account_item = self.accounts_list.currentItem()
        if account_item is None:
            return None

        account_id = account_item.data(Qt.UserRole)
        for message in get_messages(account_id):
            if message[1] == message_id:
                return message

        return None

    @staticmethod
    def _build_message_item(
        message_id: str,
        subject: str,
        from_address: str,
        favorite: bool,
    ) -> QListWidgetItem:
        """Create a list widget item for a message."""
        item_text = f"{subject} от {from_address}"
        if favorite:
            item_text += " ⭐"

        item = QListWidgetItem(item_text)
        item.setData(Qt.UserRole, message_id)
        return item