# Budget Daily — Role-Based Expense Tracker

Welcome to my very first GitHub project.

This marks my first real step into learning Python by actually building something from scratch instead of only watching tutorials. What started as a simple expense-logging loop gradually grew—one small upgrade at a time—into **Budget Daily**, a role-based command-line app where employees can register, log expenses with bill photos, and track approval and encashment status, while admins oversee company budgets, users, reports, and spending charts.

I know this code is far from perfect, and I still have a long way to go. Right now I am building my foundation in Python with the goal of moving steadily deeper into AI—and I believe the fastest way to grow is by putting real work out there and learning from people who know more than I do.

If you spot a bug, a cleaner way to write a function, a better habit I should pick up, or a concept I should study next, I would genuinely love to hear it. Thank you for taking the time to look at my first project.

## Features

### Authentication & Roles
- First-time workspace setup to create the company name, Administrator account, and optional monthly budget
- Employee registration and sign-in with unique email, unique username, and strong password validation
- Salted `PBKDF2-SHA256` password hashing (100,000 iterations; no plain-text passwords stored)
- 3-attempt sign-in prompt limit and separate Employee and Admin portals with isolated data access
- Password rules: at least 8 characters, uppercase, lowercase, number, special character (such as `@`, `#`, `$`, `!`), and no spaces

### Employee Portal
- Submit expenses in INR with automatic IST (`UTC+05:30`) timestamps and unique Transaction IDs (`TXN-YYYYMMDD-001`)
- Attach and view bill photos (`.jpg`, `.jpeg`, `.png`, `.webp`, `.heic`, `.pdf`) linked to each Transaction ID
- Dynamic custom categories sorted A–Z with `Others` pinned last
- Payment methods sorted A–Z (`Card`, `Cash`, `UPI`)
- Edit or delete `Pending` entries and resubmit `Rejected` expenses
- Track personal `Pending`, `Approved`, `Encashed`, and `Rejected` statuses alongside full expense history
- Generate custom-period reports (Today, Current Month, Specific Month & Year, Custom Date Range, All Time), filter and search, export UTF-8 CSVs, and create bar/pie spending charts

### Admin Portal
- Company dashboard showing registered accounts, employee submission progress, status totals, and monthly budget status
- Approval and encashment workflow (`Pending` -> `Approved` / `Rejected` -> `Encashed`) with admin notes and payout references
- Registered users table with per-user status totals and individual expense history inspection
- Overall and per-category monthly budgets with 80% warning and over-budget alerts (counting `Approved` and `Encashed` as committed spending)
- Company-wide reports (including Employee Summary and Budget vs. Actual), filtering (including by employee), CSV exports, and spending charts
- Full category management (default categories `Food`, `Travel`, and `Others` remain protected; deleting a custom category reassigns its expenses to `Others`)

### Profile & Account Management
- View and update profile details (name and email)
- Change account password with validation enforced

## Tech Stack
- **Python 3** standard library (`csv`, `datetime`, `getpass`, `hashlib`, `hmac`, `json`, `os`, `re`, `secrets`, `shutil`)
- **Matplotlib** (bar and pie spending charts)

## Project Structure
- `budget_daily.py` — main CLI application (v3.0)
- `requirements.txt` — Python dependency list (`matplotlib`)
- `.gitignore` — excludes private runtime JSON files, receipts, CSV exports, and generated charts
- `README.md` — project documentation

## How to Run Locally
1. Clone or download this repository and open a terminal inside the project folder.
2. Install the chart dependency:
   ```bash
   pip install -r requirements.txt
   ```
3. Launch the app:
   ```bash
   python budget_daily.py
   ```
4. Complete the one-time **Admin Setup** on first launch to create your company workspace and admin account.

*Note: On Google Colab, bill photo uploads use Colab's file picker and display inline. When run locally, the app prompts for a local file path instead.*

## Data & Privacy
Runtime files (`users.json`, `expenses.json`, `budget.json`, `categories.json`, `settings.json`, and `receipts/`) are created automatically when the app runs and are excluded from version control via `.gitignore`.

## Roadmap
- Streamlit web interface (`app.py`) for live browser deployment
- SQLite database migration replacing local JSON storage
- Modular package layout and automated unit tests
- OCR-assisted bill scanning

## Feedback & Let's Connect

Because I am just starting out, honest feedback means a lot to me. Feel free to:
- **Open an Issue** to suggest improvements, point out bugs, or share best practices I missed
- **Review the code** and let me know how you would structure or simplify it
- **Recommend next steps**—books, mini-projects, or concepts that will sharpen my Python skills and push me toward AI
- **Connect and say hello** if you are learning too, or if you enjoy mentoring beginners

I am eager to learn, open to constructive criticism, and grateful to anyone who takes a minute to help me improve.

— Salmaan
