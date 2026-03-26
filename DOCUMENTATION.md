# Project Overview

Temp Mail Desktop App is a desktop application written in Python for creating temporary email accounts, receiving messages through the mail.tm API, and storing account and message data locally in SQLite.

The application provides a graphical interface built with PySide6 and supports background message polling, local message management, favorites, and search.

⸻

# Main Features
- Create temporary email accounts
- Receive incoming messages from the mail.tm service
- Store accounts and messages in a local SQLite database
- View full message content
- Search through saved messages
- Mark messages as favorite
- Delete messages
- Delete accounts
- Update messages in the background

⸻

# Technology Stack
- Python
- PySide6
- Requests
- SQLite
- Threading

⸻

# Project Structure

```text
Temp_mail/
├── main.py
├── gui.py
├── email_client.py
├── database.py
├── requirements.txt
├── README.md
└── DOCUMENTATION.md
```

⸻

# File Description

## main.py

Application entry point.

Responsibilities:
- configure logging
- initialize the database
- create the Qt application
- create the email client
- open the main window

⸻

## gui.py

Graphical user interface built with PySide6.

Responsibilities:
- display the list of accounts
- display the list of messages
- show message contents
- handle user actions such as:
- adding an account
- deleting an account
- deleting a message
- toggling favorite
- filtering and searching messages
- receive signals from the email client and update the interface

⸻

## email_client.py

Handles communication with the mail.tm API and background message fetching.

Responsibilities:
- request available domains
- create temporary accounts
- authenticate and retrieve API token
- fetch message lists
- fetch full message contents
- store new messages in the database
- delete messages from the remote service
- start and stop background polling threads
- emit signals for GUI updates and error reporting

⸻

## database.py

SQLite database helper module.

Responsibilities:
- initialize required database tables
- save accounts
- load accounts
- delete accounts
- save messages
- load messages
- delete messages
- toggle favorite state
- provide helper lookups by account or message id

⸻

# Database Structure

The application uses SQLite with two main tables.

## accounts

Stores temporary email accounts.

Fields:
- id — local primary key
- email — email address
- password — account password
- created_at — account creation timestamp

## messages

Stores received email messages.

Fields:
- id — local primary key
- account_id — related account id
- message_id — remote message id from API
- from_address — sender email address
- subject — message subject
- created_at — message creation timestamp
- text — message body
- favorite — favorite flag

⸻

# Application Flow

## 1. Application Startup

When the application starts:
- logging is configured
- the SQLite database is initialized
- the main GUI window is created
- saved accounts are loaded from the database
- background polling starts for existing accounts

## 2. Account Creation

When the user creates a new account:
- the application requests available domains from mail.tm
- a random email and password are generated
- the account is registered through the API
- the account is saved to SQLite
- the GUI is updated
- background message polling starts for the new account

## 3. Message Fetching

For each account:
- the application authenticates using the saved email and password
- receives an access token
- requests the message list
- compares remote messages with locally stored messages
- downloads only new messages
- saves them to SQLite
- emits a signal to update the GUI

## 4. Message Deletion

When the user deletes a message:
- the application finds the related account
- authenticates again to receive a valid token
- sends a delete request to the API
- removes the message from local SQLite storage
- updates the interface

## 5. Favorites and Search

The user can:
- mark messages as favorite
- filter only favorite messages
- search through subject, sender, and message text

These operations are performed on locally stored data.

⸻

# API Usage

The application uses the public mail.tm API.

Main endpoints used:
- GET /domains
- POST /accounts
- POST /token
- GET /messages
- GET /messages/{id}
- DELETE /messages/{id}

⸻

# Design Notes

The project is organized into separate modules for:
	•	application startup
	•	GUI
	•	API communication
	•	database operations

This structure keeps the code easier to understand and maintain compared to placing all logic in a single file.

The GUI communicates with the email client through Qt signals, which helps update the interface from background operations.

⸻

# Current Limitations
- Account passwords are stored locally in SQLite
- Background polling is implemented with Python threads
- The application does not include automated tests
- There is no packaging into a standalone executable
- Error handling can still be improved for some edge cases
- The architecture can be further separated into service and repository layers

⸻

# Possible Improvements
- Add secure credential storage
- Replace polling threads with QThread or QTimer
- Add unit tests for database and API layers
- Improve validation and retry logic for network requests
- Introduce a service layer between GUI and storage/API
- Add export or backup support
- Package the application for Windows and macOS

⸻

# Target Purpose

This project is a pet-project intended to demonstrate:
- Python desktop development
- REST API integration
- SQLite data handling
- modular application structure
- basic background task management in GUI applications