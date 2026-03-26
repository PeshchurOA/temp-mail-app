"""API client and background workers for the temp mail application."""

from __future__ import annotations

import logging
import random
import string
import threading
import time

from typing import Any

import requests
from PySide6.QtCore import QObject, Signal

from database import (
    add_account,
    add_message,
    delete_account as delete_account_from_db,
    delete_message as delete_message_from_db,
    get_account_by_id,
    get_message_account_id,
    get_messages,
    toggle_favorite as toggle_favorite_in_db,
)

API_BASE_URL = "https://api.mail.tm"
FETCH_INTERVAL_SECONDS = 5
REQUEST_TIMEOUT_SECONDS = 15

logger = logging.getLogger(__name__)


class EmailClient(QObject):
    """Client for mail.tm with signals for Qt GUI updates."""

    email_generated = Signal(int, str, str)
    message_received = Signal(int, dict)
    status_updated = Signal(str)
    error_occurred = Signal(str)

    def __init__(self) -> None:
        """Initialize the API client and thread stop events storage."""
        super().__init__()
        self.session = requests.Session()
        self.stop_threads: dict[int, threading.Event] = {}

    def create_account(self) -> None:
        """Create a temp mail account in a background thread."""

        def run() -> None:
            self.status_updated.emit("Создание нового аккаунта...")

            try:
                domain = self._get_random_domain()
                if not domain:
                    return

                email_local = "".join(
                    random.choices(
                        string.ascii_lowercase + string.digits,
                        k=8,
                    )
                )
                email = f"{email_local}@{domain}"

                password = "".join(
                    random.choices(
                        string.ascii_letters + string.digits,
                        k=12,
                    )
                )

                response = self.session.post(
                    f"{API_BASE_URL}/accounts",
                    json={"address": email, "password": password},
                    timeout=REQUEST_TIMEOUT_SECONDS,
                )

                if response.status_code != 201:
                    self._emit_error(
                        f"Ошибка регистрации аккаунта: {response.text}"
                    )
                    return

                account_id = add_account(email, password)
                if account_id is None:
                    self._emit_error(
                        f"Аккаунт с email {email} уже существует."
                    )
                    return

                self.email_generated.emit(account_id, email, password)
                self.status_updated.emit(f"Аккаунт {email} успешно создан.")
                logger.info("Аккаунт успешно создан: %s", email)

            except requests.RequestException as error:
                self._emit_error(
                    f"Ошибка при регистрации аккаунта: {error}"
                )

        threading.Thread(target=run, daemon=True).start()

    def _get_random_domain(self) -> str | None:
        """Get a random available domain from the API."""
        try:
            response = self.session.get(
                f"{API_BASE_URL}/domains",
                timeout=REQUEST_TIMEOUT_SECONDS,
            )

            if response.status_code != 200:
                self._emit_error(f"Ошибка получения доменов: {response.text}")
                return None

            data = response.json()
            domains = [
                domain["domain"]
                for domain in data.get("hydra:member", [])
                if domain.get("domain")
            ]

            if not domains:
                self._emit_error("Нет доступных доменов.")
                return None

            return random.choice(domains)

        except requests.RequestException as error:
            self._emit_error(f"Ошибка при получении доменов: {error}")
            return None

    def get_token(self, email: str, password: str) -> str | None:
        """Return the auth token for an email account."""
        try:
            response = self.session.post(
                f"{API_BASE_URL}/token",
                json={"address": email, "password": password},
                timeout=REQUEST_TIMEOUT_SECONDS,
            )

            if response.status_code != 200:
                self._emit_error(f"Ошибка получения токена: {response.text}")
                return None

            data = response.json()
            token = data.get("token")

            if token:
                logger.debug("Токен получен для %s.", email)

            return token

        except requests.RequestException as error:
            self._emit_error(f"Ошибка при получении токена: {error}")
            return None

    def fetch_messages(self, account_id: int) -> None:
        """Fetch remote messages for a saved account."""
        account = get_account_by_id(account_id)
        if account is None:
            self._emit_error(f"Аккаунт с ID {account_id} не найден.")
            return

        _, email, password = account
        token = self.get_token(email, password)
        if not token:
            return

        headers = {"Authorization": f"Bearer {token}"}

        try:
            response = self.session.get(
                f"{API_BASE_URL}/messages",
                headers=headers,
                timeout=REQUEST_TIMEOUT_SECONDS,
            )

            if response.status_code != 200:
                self._emit_error(f"Ошибка получения сообщений: {response.text}")
                return

            data = response.json()
            messages = data.get("hydra:member", [])

            self.status_updated.emit(
                f"Получено {len(messages)} сообщений для {email}."
            )
            logger.info("Получено %s сообщений для %s.", len(messages), email)

            existing_message_ids = {
                message[1] for message in get_messages(account_id)
            }

            for message in messages:
                remote_message_id = message.get("id")
                if not remote_message_id:
                    continue

                if remote_message_id in existing_message_ids:
                    continue

                self._fetch_and_store_message(
                    account_id=account_id,
                    token=token,
                    message_id=remote_message_id,
                )

        except requests.RequestException as error:
            self._emit_error(f"Ошибка при получении сообщений: {error}")

    def _fetch_and_store_message(
        self,
        account_id: int,
        token: str,
        message_id: str,
    ) -> None:
        """Fetch one message by id and store it locally."""
        headers = {"Authorization": f"Bearer {token}"}

        try:
            response = self.session.get(
                f"{API_BASE_URL}/messages/{message_id}",
                headers=headers,
                timeout=REQUEST_TIMEOUT_SECONDS,
            )

            if response.status_code != 200:
                self._emit_error(f"Ошибка чтения сообщения: {response.text}")
                return

            message_data = response.json()
            from_address = message_data.get("from", {}).get("address", "Unknown")
            subject = message_data.get("subject", "(Без темы)")
            created_at = message_data.get("createdAt", "")
            text = message_data.get("text", "")

            add_message(
                account_id,
                message_id,
                from_address,
                subject,
                created_at,
                text,
            )

            logger.info("Сообщение добавлено: %s от %s", subject, from_address)

            self.message_received.emit(
                account_id,
                {
                    "from_address": from_address,
                    "subject": subject,
                    "created_at": created_at,
                    "text": text,
                    "favorite": 0,
                    "message_id": message_id,
                },
            )

        except requests.RequestException as error:
            self._emit_error(f"Ошибка при чтении сообщения: {error}")

    def start_fetching_loop(self, account_id: int) -> None:
        """Start background polling for an account if not running."""
        if account_id in self.stop_threads:
            return

        stop_event = threading.Event()
        self.stop_threads[account_id] = stop_event

        def run() -> None:
            while not stop_event.is_set():
                self.fetch_messages(account_id)

                for _ in range(FETCH_INTERVAL_SECONDS):
                    if stop_event.is_set():
                        break
                    time.sleep(1)

        threading.Thread(target=run, daemon=True).start()

    def delete_account(self, account_id: int) -> None:
        """Delete an account locally and stop its polling thread."""

        def run() -> None:
            self.status_updated.emit("Удаление аккаунта...")

            stop_event = self.stop_threads.pop(account_id, None)
            if stop_event is not None:
                stop_event.set()

            delete_account_from_db(account_id)
            self.status_updated.emit("Аккаунт удалён.")
            logger.info("Аккаунт с ID %s удалён.", account_id)

        threading.Thread(target=run, daemon=True).start()

    def delete_message(self, message_id: str) -> None:
        """Delete a message on the server and in the local database."""

        def run() -> None:
            self.status_updated.emit("Удаление сообщения...")

            account_id = get_message_account_id(message_id)
            if account_id is None:
                self._emit_error("Сообщение не найдено в базе данных.")
                return

            account = get_account_by_id(account_id)
            if account is None:
                self._emit_error("Аккаунт не найден.")
                return

            _, email, password = account
            token = self.get_token(email, password)
            if not token:
                return

            headers = {"Authorization": f"Bearer {token}"}

            try:
                response = self.session.delete(
                    f"{API_BASE_URL}/messages/{message_id}",
                    headers=headers,
                    timeout=REQUEST_TIMEOUT_SECONDS,
                )

                if response.status_code != 204:
                    self._emit_error(f"Ошибка удаления сообщения: {response.text}")
                    return

                delete_message_from_db(message_id)
                self.status_updated.emit("Сообщение удалено.")
                logger.info("Сообщение с ID %s удалено.", message_id)

            except requests.RequestException as error:
                self._emit_error(f"Ошибка при удалении сообщения: {error}")

        threading.Thread(target=run, daemon=True).start()

    def toggle_favorite(self, message_id: str, favorite: bool) -> None:
        """Toggle the local favorite flag for a message."""

        def run() -> None:
            self.status_updated.emit("Обновление избранного...")
            toggle_favorite_in_db(message_id, favorite)
            self.status_updated.emit("Избранное обновлено.")

            action = "добавлено в избранное" if favorite else "удалено из избранного"
            logger.info("Сообщение с ID %s %s.", message_id, action)

        threading.Thread(target=run, daemon=True).start()

    def _emit_error(self, message: str) -> None:
        """Emit an error signal and write the message to logs."""
        self.error_occurred.emit(message)
        logger.error(message)