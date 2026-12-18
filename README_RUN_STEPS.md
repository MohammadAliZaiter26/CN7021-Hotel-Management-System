# How to Run This Project on Localhost (Beginner Guide)

## First, an important note about the technology

This project is **Python + Flask** (not PHP). So:

- You do **not** need XAMPP/WAMP, Apache, or the `htdocs` folder.
- Flask has its own small web server. You start it with `python run.py`.
- You can put the project folder **anywhere** (for example `C:\Projects\`).

There are two ways to run it. **Choose Option A unless your teacher requires MySQL.**

| | Option A: SQLite (recommended) | Option B: MySQL |
|---|---|---|
| Needs a database server? | No | Yes |
| Difficulty | Easy | Medium |
| Good for | Seeing the website work | Coursework that must use MySQL |

---

## 1. Software you need

| Software | Version | Download | Needed for |
|---|---|---|---|
| Python | 3.12 recommended (3.11 or newer works) | https://www.python.org/downloads/ | Everything |
| MySQL Community Server | 8.x (8.4 LTS is current) | https://dev.mysql.com/downloads/mysql/ | Option B only |
| MySQL Workbench (optional, to run the .sql file) | 8.x | https://dev.mysql.com/downloads/workbench/ | Option B only |
| Docker Desktop (optional) | latest | https://www.docker.com/products/docker-desktop/ | Only if you prefer Docker Compose |

**When installing Python on Windows, tick "Add python.exe to PATH".** This avoids the most common beginner problem.

Check it worked. Open PowerShell and type:

```
python --version
```

You should see something like `Python 3.12.x`. (If `python` is not found, try `py --version`.)

---

## 2. Extract the ZIP

1. Right-click `HotelManagementSystem_ReadyToRun.zip` and choose **Extract All...**
2. Open the extracted `HotelManagementSystem_ReadyToRun` folder; it directly contains `run.py`, `manage.py` and `requirements.txt`. **This is the project folder.** All commands below are typed inside it.

> Tip (Windows): in the project folder, click the address bar, type `powershell`, and press Enter. A PowerShell window opens already in the right folder.

---

## 3. Option A: Run with SQLite (easiest)

Type these commands one at a time in PowerShell, inside the project folder.

**Step 1. Create a virtual environment (a private box for this project's packages)**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

You should now see `(.venv)` at the start of the line.
If PowerShell says scripts are disabled, run this first, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

**Step 2. Install the required packages** (needs internet)

```powershell
python -m pip install -r requirements.txt
```

**Step 3. Create your settings file**

```powershell
Copy-Item .env.sqlite.example .env
```

Open `.env` in Notepad and change at least:

- `ADMIN_EMAIL` (any email, for example `admin@example.com`)
- `ADMIN_PASSWORD` (**12 or more characters**, or the next step will refuse it)
- `SECRET_KEY` (any long random text)

Leave `DATABASE_URL=sqlite:///instance/hotel_dev.db` as it is.

**Step 4. Create the database tables, demo rooms, and the admin account**

```powershell
python manage.py init-db
python manage.py seed-rooms
python manage.py create-admin
```

You should see: `Database schema verified/created...`, `Demonstration rooms available.`, and `Administrator created...`.

**Step 5. Start the website**

```powershell
python run.py
```

Leave this window open. The website runs while it is open. Press `Ctrl + C` to stop it.

**Step 6. Open it in your browser**

### http://127.0.0.1:5000

(`http://localhost:5000` also works.)

---

## 4. Option B: Run with MySQL

Do steps 1 and 2 from Option A first (virtual environment and `pip install`). Then:

**Step 1. Make sure MySQL is running.** The default port is 3306.

**Step 2. Create the database and user.** The file `sql/create_database.sql` does this.

1. Open the file in Notepad.
2. Replace **both** `REPLACE_WITH_UNIQUE_PASSWORD` with the **same** password you choose. Remember it.
3. Run it as the MySQL `root` user:
   - **MySQL Workbench:** open a connection, choose File > Open SQL Script, pick the file, click the lightning bolt.
   - **phpMyAdmin (for example from XAMPP):** log in, click the **SQL** tab, paste the whole file, click **Go**.

> **What this .sql file does NOT do:** it creates only the empty database `hotel_management` and the user `hotel_user`. It does not create tables. The tables are created automatically in step 4 below (`python manage.py init-db`). So there is no "import tables" step.
>
> **XAMPP note:** XAMPP ships MariaDB, not MySQL. The project is written and documented for MySQL 8. MariaDB may work, but it was **not tested** here. If you have trouble, use real MySQL 8 or Option A.

**Step 3. Create your settings file**

```powershell
Copy-Item .env.example .env
```

Open `.env` and edit:

- `DATABASE_URL`: this is where the **database credentials** go. Format:
  `mysql+pymysql://hotel_user:YOUR_PASSWORD@127.0.0.1:3306/hotel_management?charset=utf8mb4`
  Replace `YOUR_PASSWORD` with the password from Step 2. If the password contains special characters, they must be URL-encoded (for example `@` becomes `%40`, `#` becomes `%23`). A simple letters-and-numbers password avoids this.
- `SECRET_KEY`: any long random text.
- `ADMIN_EMAIL` and `ADMIN_PASSWORD` (12+ characters).

**Step 4. Create tables, rooms, and the admin, then start**

```powershell
python manage.py init-db
python manage.py seed-rooms
python manage.py create-admin
python run.py
```

**Step 5. Open http://127.0.0.1:5000**

---

## 5. Login details

**There are no built-in default usernames or passwords in the code.** You create them:

| Role | How to get an account | Login |
|---|---|---|
| Administrator | `python manage.py create-admin` | The `ADMIN_EMAIL` and `ADMIN_PASSWORD` you wrote in `.env` |
| Customer | Click **Create account** on the website | The email and password you register (password 12+ characters) |
| Receptionist | Log in as admin, open **Administration > Staff accounts**, create one | The email and password the admin enters (12+ characters) |

If you used `.env.sqlite.example` without changing it, the admin login would be `admin@example.com` / `ChangeMe-Admin-2026`. These are only example values from this guide. Change them. After the admin exists, you can delete the `ADMIN_PASSWORD` line from `.env`.

---

## 6. Quick things to try

1. Register a customer account, log in, open **Explore rooms**, choose a room, pick future dates, click **Confirm reservation**.
2. Log in as admin to see the dashboard, add or edit rooms, and create a receptionist.
3. Log in as the receptionist. **Check in** is only available on or after the arrival date (and before the departure date). This is a business rule, not a bug.
4. To see the "email" messages: `python manage.py send-notifications`. In `console` mode this prints pretend emails in the terminal. It does not send real email.

Booking rules you may notice: check-in cannot be in the past, check-out must be after check-in, and a stay cannot be longer than 90 nights.

---

## 7. Optional: run the automated tests

```powershell
python -m pytest -q tests/test_services.py tests/test_web.py
```

(`tests/test_mysql_concurrency.py` is skipped unless you set up a special test database. You can ignore it.)

---

## 8. Common errors and fixes

| What you see | Why | Fix |
|---|---|---|
| `'python' is not recognized` | Python is not on PATH | Reinstall Python and tick "Add python.exe to PATH", or use `py` instead of `python` |
| Script is disabled / `Activate.ps1 cannot be loaded` | PowerShell security setting | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then activate again. Or skip activating and use `.\.venv\Scripts\python.exe` for every command |
| `ModuleNotFoundError: No module named 'flask'` (or `sqlalchemy`, `dotenv`, `pymysql`) | Packages not installed, or `(.venv)` is not active | Activate the venv, then run `python -m pip install -r requirements.txt` |
| `pip` cannot download anything | No internet or proxy | Connect to the internet and try again |
| `'cryptography' package is required for sha256_password or caching_sha2_password auth` | MySQL 8 login needs this package | Run `python -m pip install -r requirements.txt` again (it is now included in `requirements.txt`) |
| `Address already in use` / port 5000 busy (common on macOS) | Another program uses port 5000 | Add `PORT=5001` to `.env`, run again, open `http://127.0.0.1:5001` |
| `Access denied for user 'hotel_user'` | Password in `.env` does not match the one in the .sql file | Use the same password in both. URL-encode special characters |
| `Can't connect to MySQL server` / `Unknown database` | MySQL is not running, wrong port, or the .sql file was not run | Start MySQL, check the port (3306), run `sql/create_database.sql` |
| `Set ADMIN_EMAIL and ADMIN_PASSWORD (12+ characters) in .env first.` | `.env` missing, misnamed, or password too short | Make sure the file is named exactly `.env` (not `.env.txt`) and the password has 12+ characters |
| `Email already registered; existing accounts are never promoted automatically.` | The admin was already created | This is fine. Just log in |
| Home page says "No rooms available yet" | Demo rooms not loaded | `python manage.py seed-rooms` |
| Blank page or "Internal Server Error" | A Python error | Look at the terminal where `python run.py` is running. The error message is printed there |
| `CSRF validation failed. Refresh the page and retry.` | Expired or blocked cookie | Refresh the page and try again. Make sure browser cookies are allowed. Do not set `COOKIE_SECURE=true` on plain `http` |
| Changes to `.env` seem ignored | The server reads `.env` only at startup | Stop with `Ctrl + C` and run `python run.py` again |
| "Missing extension" type errors | (PHP term) not applicable here | In Python the equivalent is a missing package: run the `pip install` command |

---

## 9. Optional: Docker Compose (MySQL in a container)

Only if you have Docker Desktop. Put the values `MYSQL_PASSWORD`, `MYSQL_ROOT_PASSWORD`, `SECRET_KEY`, `ADMIN_EMAIL`, `ADMIN_PASSWORD` in a `.env` file first (see the main `README.md`), then:

```
docker compose up --build -d
docker compose exec web python manage.py create-admin
```

Open http://127.0.0.1:5000. This path was **not run** during this fix. It is documented in the original `README.md`.
