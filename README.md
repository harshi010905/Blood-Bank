# 🩸 Blood Bank Donor System

A web-based Blood Bank Management System built with **Python (Flask)** that connects blood banks, hospitals, doctors, and donors across Andhra Pradesh. It enables real-time inventory tracking, blood requirement posting, donor search, and donation management.

---

## ✨ Features

| Role | Capabilities |
|------|-------------|
| **Blood Bank** | Manage blood inventory, fulfill blood requirements, view messaging |
| **Hospital** | Post blood requirements, manage inventory, search donors |
| **Doctor** | Post blood requirements, coordinate transfusions |
| **Donor** | Register, log donations, view donation history, manage availability |
| **Public** | Search blood banks by blood group & district (no login needed) |

### Core Modules
- 🔐 **Authentication** — Role-based login/register with strong password enforcement
- 🏥 **Inventory Management** — Track all 8 blood groups (A+, A-, B+, B-, O+, O-, AB+, AB-) per entity
- 📋 **Requirements Board** — Post & fulfill urgent blood requirements with smart matchmaking
- 🔍 **Donor & Bank Search** — Filter by blood group, district, area, and zip code
- 💉 **Donation Tracking** — Log Whole Blood, Plasma, and Platelet donations with cooldown enforcement
- 📢 **Public Directory** — Browse registered blood banks and hospitals without logging in
- 💬 **Messaging** — Internal notifications with unread count badge

---

## 🛠️ Tech Stack

- **Backend:** Python 3, Flask 2.3
- **Auth:** Werkzeug password hashing (bcrypt-compatible)
- **Database:** JSON flat-file storage (no external DB required)
- **Frontend:** Jinja2 templates (HTML/CSS)

---

## 🚀 Getting Started

### 1. Clone the repository
```bash
git clone https://github.com/harshi010905/Blood-Bank.git
cd Blood-Bank
```

### 2. Create and activate a virtual environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the application
```bash
python app.py
```

Visit **http://127.0.0.1:5000** in your browser.

---

## 📁 Project Structure

```
Blood-Bank/
├── app.py                    # Main Flask application
├── requirements.txt          # Python dependencies
├── BloodDonorSystem_PRD.txt  # Product requirements document
├── data/                     # Auto-generated JSON data files
│   ├── users.json
│   ├── inventory.json
│   ├── requirements.json
│   ├── donations.json
│   ├── messages.json
│   └── camps.json
└── templates/                # Jinja2 HTML templates
```

> **Note:** The `data/` directory and all JSON files are created automatically on first run with sample data.

---

## 👥 Sample Accounts (auto-created on first run)

| Username | Role | Password |
|----------|------|----------|
| `bank_central` | Blood Bank | *(set on first login)* |
| `hospital_city` | Hospital | *(set on first login)* |
| `dr_smith` | Doctor | *(set on first login)* |
| `donor_jane` | Donor | *(set on first login)* |

> Register a new account for full access. Password must be **8+ characters** with uppercase, lowercase, number, and special character.

---

## 🌍 Coverage

Currently supports districts across **Andhra Pradesh**, including:
Guntur, Visakhapatnam, Krishna, Kurnool, Chittoor, East Godavari, West Godavari, Nellore, Srikakulam, Vizianagaram, Prakasam, Anantapur, YSR Kadapa.

---

## 📄 License

This project is open-source and available under the [MIT License](LICENSE).
