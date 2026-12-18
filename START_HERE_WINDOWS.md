# Start Here — Windows

This ZIP has been arranged so that `run.py`, `manage.py`, and `requirements.txt` are directly inside the extracted project folder. There is no nested `HotelManagementSystem_Fixed/Enhanced_Hotel_Management_Web` path and no prebuilt virtual environment from another computer.

## 1. Requirements

- Windows 10/11
- Python 3.12 or 3.13 recommended (Python 3.11+ is intended by the project documentation)
- Internet connection for the first package installation

Check Python from PowerShell:

```powershell
py --version
py -0p
```

If Python is missing, install Python 3.12 or 3.13 from https://www.python.org/downloads/windows/ and enable the Python Launcher during installation. Do not copy a `.venv` folder from another computer or Python version.

## 2. Install and prepare

1. Extract the ZIP.
2. Open the extracted `HotelManagementSystem_ReadyToRun` folder in VS Code.
3. Double-click `setup_windows.bat` once. It creates a local `.venv`, installs `requirements.txt`, creates the SQLite database, adds demo rooms, and creates the admin account from `.env` settings.
4. If Windows blocks the batch file, open a terminal in this folder and run the commands below.

PowerShell alternative:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.sqlite.example .env
.\.venv\Scripts\python.exe manage.py init-db
.\.venv\Scripts\python.exe manage.py seed-rooms
.\.venv\Scripts\python.exe manage.py create-admin
```

If `.env` already exists, do not overwrite it. Check `ADMIN_EMAIL`, `ADMIN_PASSWORD` (minimum 12 characters), and `SECRET_KEY` in that file before creating the admin account.

## 3. Start the website

Double-click `run_windows.bat`, or run:

```powershell
.\.venv\Scripts\python.exe run.py
```

Open **http://127.0.0.1:5000**. Keep the terminal window open while using the website. Press `Ctrl+C` in that window to stop the local server.

## 4. Demo administrator login

With the supplied `.env.sqlite.example` settings, the demo credentials are:

- Email: `admin@example.com`
- Password: `ChangeMe-Admin-2026`

Change the demo password before using this application beyond a local classroom demonstration. If the admin was created previously, `create-admin` reports that the email is already registered; simply use the existing account.

## 5. Included functions

The current source includes customer registration/login, room browsing and availability, reservation creation/cancellation, admin room and staff management, receptionist check-in/check-out, invoice generation, reporting, audit logging, and a notification outbox. The default notification mode is `console`: it prints demo email messages in the terminal. Real email requires SMTP credentials in `.env`.

**Payment limitation:** the supplied source generates invoices but does not implement a real card-payment gateway or a cash-payment collection/settlement workflow. An invoice is not proof that payment was collected. Do not enter real card details into this demo.

## 6. Troubleshooting

- `No runtime installed that matches 3.12`: use `py -0p` to see installed versions. Install Python 3.12/3.13, or use `py -3` if a supported Python 3.11+ runtime is already installed.
- `requirements.txt not found`: make sure the terminal's current folder contains `run.py`, `manage.py`, and `requirements.txt`. Run `Get-ChildItem` to check.
- `No module named flask`: run `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` from this folder.
- Port 5000 busy: add `PORT=5001` to `.env`, restart, and open `http://127.0.0.1:5001`.
- `127.0.0.1` is local to your computer. Other people cannot use your localhost address; online sharing requires deployment/hosting.

## 7. Tests

After installing dependencies, run:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_services.py tests/test_web.py
```

The MySQL concurrency test requires a separately configured MySQL test database and is not part of the default SQLite setup.
