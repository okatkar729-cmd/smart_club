# Smart Club Management System

A full-stack web application for managing college clubs, built with **Python Flask** and **MongoDB**.

---

## 🗂️ Project Structure

```
smart_club/
├── app.py                    ← Flask backend (all routes + MongoDB logic)
├── requirements.txt
├── templates/
│   ├── base.html             ← Sidebar layout (shared)
│   ├── login.html            ← Login page
│   ├── dashboard.html        ← Summary cards + recent activity
│   ├── members.html          ← CRUD for members
│   ├── clubs.html            ← CRUD for clubs
│   ├── membership.html       ← Many-to-many junction (member ↔ club)
│   ├── events.html           ← CRUD for events
│   ├── attendance.html       ← Per-event attendance marking
│   └── fees.html             ← Fee records + payment tracking
└── static/
    ├── css/style.css         ← Full custom stylesheet
    └── js/main.js            ← Animations + interactivity
```

---

## ⚡ Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Start MongoDB
Make sure MongoDB is running locally:
```bash
mongod --dbpath /data/db
```

Or use MongoDB Atlas — set the `MONGO_URI` environment variable:
```bash
export MONGO_URI="mongodb+srv://user:pass@cluster.mongodb.net/"
```

### 3. Run the App
```bash
python app.py
```

Open **http://localhost:5000** in your browser.

### 4. Login
| Username | Password | Role  |
|----------|----------|-------|
| admin    | admin123 | Admin |

---

## 🗃️ MongoDB Collections (Equivalent to SQL Tables)

| Collection   | Fields                                               | Relationships |
|--------------|------------------------------------------------------|---------------|
| `members`    | name, department, year, email, phone                | Referenced by membership, attendance, fees |
| `clubs`      | name, president, founded_year, category, description | Referenced by membership, events |
| `membership` | member_id, club_id, role, joined_at                 | Junction: members ↔ clubs (M:N) |
| `events`     | name, date, club_id, location, description          | FK → clubs |
| `attendance` | event_id, member_id, status, marked_at              | FK → events, members |
| `fees`       | member_id, club_id, amount, fee_type, due_date, status | FK → members, clubs |

---

## 🔹 Modules

1. **Dashboard** — Summary cards (members, clubs, events, fees) + recent activity
2. **Members** — Add/Edit/Delete with search & filter by department
3. **Clubs** — Card-based club management with member counts
4. **Membership** — Assign members to clubs (many-to-many relationship)
5. **Events** — Create events linked to clubs, view with status
6. **Attendance** — Select event → mark each member Present/Absent
7. **Fees** — Add fee records, mark paid/unpaid, track totals

---

## 🔒 Roles

- **Admin** — Full CRUD access to all modules
- **Member** — Read-only view (no add/edit/delete)

To create a member-role user, add to MongoDB:
```json
{
  "username": "student1",
  "password": "pass123",
  "role": "member"
}
```
