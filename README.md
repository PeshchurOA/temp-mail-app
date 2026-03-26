# Temp Mail Desktop App

A Python desktop application for creating temporary email addresses, receiving messages through the mail.tm API, and storing messages locally in SQLite.

## Features
- Create temporary email accounts
- Receive incoming messages through mail.tm
- Store accounts and messages locally in SQLite
- View full message content
- Search through messages
- Add messages to favorites
- Delete messages
- Delete accounts
- Graphical user interface built with PySide6

## Tech Stack
- Python
- PySide6
- Requests
- SQLite
- Threading

## Project Structure

```text
Temp_mail/
├── main.py
├── gui.py
├── email_client.py
├── database.py
├── requirements.txt
└── README.md
```

## Run
### 1.	Clone the repository:

```bash
git clone <your-repository-url>
cd Temp_mail
```

### 2.	Create a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

For Windows:
```bash
.venv\Scripts\activate
```

### 3.	Install dependencies:

```bash
pip install -r requirements.txt
```

### 4.	Run the application:

```bash
python main.py
```
## How It Works

The application uses the mail.tm API to:
- create temporary email accounts
- receive an access token
- fetch incoming messages
- delete messages

Accounts and messages are stored locally in an SQLite database.

Current Limitations
- Account passwords are stored locally in SQLite
- Background message polling is implemented with threads
- The project does not include automated tests
- There is no standalone executable build yet

Possible Improvements
- Secure storage for sensitive credentials
- Refactor background tasks using QThread or QTimer
- Add unit tests
- Improve the architecture by introducing a separate service layer
- Package the application as .exe / .app

Screenshot
![Picture 1.png](Picture%201.png)