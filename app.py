from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from pymongo import MongoClient
from bson.objectid import ObjectId
from datetime import datetime, date
from functools import wraps
import os

app = Flask(__name__)
app.secret_key = "smart_club_secret_2024"

# ─── MongoDB Connection ─────────────────────────────────────────────────────
MONGO_URI = "mongodb+srv://okatkar729_db_user:admin123@cluster0.f3f53ob.mongodb.net/?appName=Cluster0"
client = MongoClient(MONGO_URI)
db = client["smart_club_db"]

# Collections
members_col     = db["members"]
clubs_col       = db["clubs"]
membership_col  = db["membership"]
events_col      = db["events"]
attendance_col  = db["attendance"]
fees_col        = db["fees"]
users_col       = db["users"]

# ─── Seed admin user on startup ─────────────────────────────────────────────
def seed_admin():
    if not users_col.find_one({"username": "admin"}):
        users_col.insert_one({
            "username": "admin",
            "password": "admin123",   # plain text for demo
            "role": "admin",
            "created_at": datetime.utcnow()
        })

seed_admin()

# ─── Auth decorator ─────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login"))
        if session.get("role") != "admin":
            flash("Admin access required.", "danger")
            return redirect(url_for("dashboard"))
        return f(*args, **kwargs)
    return decorated

# ─── Helpers ────────────────────────────────────────────────────────────────
def obj_to_dict(obj):
    if obj:
        obj["_id"] = str(obj["_id"])
    return obj

def list_to_dict(lst):
    for o in lst:
        o["_id"] = str(o["_id"])
    return lst

# ═══════════════════════════════════════════════════════════════════════════════
#  AUTH ROUTES
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/", methods=["GET"])
def index():
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        user = users_col.find_one({"username": username, "password": password})
        if user:
            session["user"] = username
            session["role"] = user.get("role", "member")
            flash(f"Welcome back, {username}!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))

# ═══════════════════════════════════════════════════════════════════════════════
#  DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/dashboard")
@login_required
def dashboard():
    total_members = members_col.count_documents({})
    total_clubs   = clubs_col.count_documents({})
    total_events  = events_col.count_documents({})

    today_str = date.today().isoformat()
    upcoming  = events_col.count_documents({"date": {"$gte": today_str}})

    recent_members = list_to_dict(list(members_col.find().sort("_id", -1).limit(5)))
    recent_events  = list_to_dict(list(events_col.find().sort("_id", -1).limit(5)))

    # Fee stats
    total_fees_collected = 0
    for f in fees_col.find({"status": "Paid"}):
        total_fees_collected += f.get("amount", 0)

    unpaid_count = fees_col.count_documents({"status": "Unpaid"})

    return render_template("dashboard.html",
        total_members=total_members,
        total_clubs=total_clubs,
        total_events=total_events,
        upcoming=upcoming,
        recent_members=recent_members,
        recent_events=recent_events,
        total_fees_collected=total_fees_collected,
        unpaid_count=unpaid_count
    )

# ═══════════════════════════════════════════════════════════════════════════════
#  MEMBERS
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/members")
@login_required
def members():
    search = request.args.get("search", "")
    dept   = request.args.get("dept", "")
    query  = {}
    if search:
        query["$or"] = [
            {"name":  {"$regex": search, "$options": "i"}},
            {"email": {"$regex": search, "$options": "i"}}
        ]
    if dept:
        query["department"] = dept

    all_members = list_to_dict(list(members_col.find(query).sort("name", 1)))
    departments = members_col.distinct("department")
    return render_template("members.html", members=all_members, departments=departments,
                           search=search, dept=dept)

@app.route("/members/add", methods=["POST"])
@admin_required
def add_member():
    name   = request.form.get("name", "").strip()
    dept   = request.form.get("department", "").strip()
    year   = request.form.get("year", "").strip()
    email  = request.form.get("email", "").strip()
    phone  = request.form.get("phone", "").strip()

    if not name or not email:
        flash("Name and email are required.", "danger")
        return redirect(url_for("members"))

    if members_col.find_one({"email": email}):
        flash("Email already exists.", "danger")
        return redirect(url_for("members"))

    members_col.insert_one({
        "name": name, "department": dept, "year": year,
        "email": email, "phone": phone,
        "created_at": datetime.utcnow()
    })
    flash(f"Member '{name}' added successfully.", "success")
    return redirect(url_for("members"))

@app.route("/members/edit/<member_id>", methods=["POST"])
@admin_required
def edit_member(member_id):
    members_col.update_one({"_id": ObjectId(member_id)}, {"$set": {
        "name":       request.form.get("name", "").strip(),
        "department": request.form.get("department", "").strip(),
        "year":       request.form.get("year", "").strip(),
        "email":      request.form.get("email", "").strip(),
        "phone":      request.form.get("phone", "").strip(),
    }})
    flash("Member updated.", "success")
    return redirect(url_for("members"))

@app.route("/members/delete/<member_id>")
@admin_required
def delete_member(member_id):
    members_col.delete_one({"_id": ObjectId(member_id)})
    membership_col.delete_many({"member_id": member_id})
    attendance_col.delete_many({"member_id": member_id})
    fees_col.delete_many({"member_id": member_id})
    flash("Member deleted.", "info")
    return redirect(url_for("members"))

# ═══════════════════════════════════════════════════════════════════════════════
#  CLUBS
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/clubs")
@login_required
def clubs():
    all_clubs = list_to_dict(list(clubs_col.find().sort("name", 1)))
    for club in all_clubs:
        club["member_count"] = membership_col.count_documents({"club_id": club["_id"]})
    return render_template("clubs.html", clubs=all_clubs)

@app.route("/clubs/add", methods=["POST"])
@admin_required
def add_club():
    name      = request.form.get("name", "").strip()
    president = request.form.get("president", "").strip()
    founded   = request.form.get("founded_year", "").strip()
    category  = request.form.get("category", "").strip()
    desc      = request.form.get("description", "").strip()

    if not name:
        flash("Club name is required.", "danger")
        return redirect(url_for("clubs"))

    if clubs_col.find_one({"name": {"$regex": f"^{name}$", "$options": "i"}}):
        flash("Club already exists.", "danger")
        return redirect(url_for("clubs"))

    clubs_col.insert_one({
        "name": name, "president": president,
        "founded_year": founded, "category": category,
        "description": desc, "created_at": datetime.utcnow()
    })
    flash(f"Club '{name}' created.", "success")
    return redirect(url_for("clubs"))

@app.route("/clubs/delete/<club_id>")
@admin_required
def delete_club(club_id):
    clubs_col.delete_one({"_id": ObjectId(club_id)})
    membership_col.delete_many({"club_id": club_id})
    flash("Club deleted.", "info")
    return redirect(url_for("clubs"))

# ═══════════════════════════════════════════════════════════════════════════════
#  MEMBERSHIP
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/membership")
@login_required
def membership():
    all_members = list_to_dict(list(members_col.find().sort("name", 1)))
    all_clubs   = list_to_dict(list(clubs_col.find().sort("name", 1)))

    memberships = list_to_dict(list(membership_col.find()))
    for m in memberships:
        member = members_col.find_one({"_id": ObjectId(m["member_id"])})
        club   = clubs_col.find_one({"_id": ObjectId(m["club_id"])})
        m["member_name"] = member["name"] if member else "Unknown"
        m["club_name"]   = club["name"]   if club   else "Unknown"
        m["department"]  = member.get("department","") if member else ""

    return render_template("membership.html",
        members=all_members, clubs=all_clubs, memberships=memberships)

@app.route("/membership/assign", methods=["POST"])
@admin_required
def assign_membership():
    member_id = request.form.get("member_id", "").strip()
    club_id   = request.form.get("club_id", "").strip()
    role      = request.form.get("role", "Member")

    if membership_col.find_one({"member_id": member_id, "club_id": club_id}):
        flash("This member is already in the club.", "warning")
        return redirect(url_for("membership"))

    member = members_col.find_one({"_id": ObjectId(member_id)})
    club   = clubs_col.find_one({"_id": ObjectId(club_id)})
    if not member or not club:
        flash("Invalid member or club.", "danger")
        return redirect(url_for("membership"))

    membership_col.insert_one({
        "member_id": member_id, "club_id": club_id,
        "role": role, "joined_at": datetime.utcnow()
    })
    flash(f"'{member['name']}' assigned to '{club['name']}'.", "success")
    return redirect(url_for("membership"))

@app.route("/membership/remove/<mem_id>")
@admin_required
def remove_membership(mem_id):
    membership_col.delete_one({"_id": ObjectId(mem_id)})
    flash("Membership removed.", "info")
    return redirect(url_for("membership"))

# ═══════════════════════════════════════════════════════════════════════════════
#  EVENTS
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/events")
@login_required
def events():
    all_clubs  = list_to_dict(list(clubs_col.find().sort("name", 1)))
    filter_club = request.args.get("club_id", "")
    query = {}
    if filter_club:
        query["club_id"] = filter_club

    all_events = list_to_dict(list(events_col.find(query).sort("date", -1)))
    for ev in all_events:
        club = clubs_col.find_one({"_id": ObjectId(ev["club_id"])}) if ev.get("club_id") else None
        ev["club_name"] = club["name"] if club else "—"
        ev["attendee_count"] = attendance_col.count_documents({
            "event_id": ev["_id"], "status": "Present"
        })

    today = date.today().isoformat()
    return render_template("events.html",
        events=all_events, clubs=all_clubs, today=today, filter_club=filter_club)

@app.route("/events/add", methods=["POST"])
@admin_required
def add_event():
    name     = request.form.get("name", "").strip()
    ev_date  = request.form.get("date", "").strip()
    club_id  = request.form.get("club_id", "").strip()
    location = request.form.get("location", "").strip()
    desc     = request.form.get("description", "").strip()

    if not name or not ev_date or not club_id:
        flash("Name, date, and club are required.", "danger")
        return redirect(url_for("events"))

    events_col.insert_one({
        "name": name, "date": ev_date, "club_id": club_id,
        "location": location, "description": desc,
        "created_at": datetime.utcnow()
    })
    flash(f"Event '{name}' created.", "success")
    return redirect(url_for("events"))

@app.route("/events/delete/<event_id>")
@admin_required
def delete_event(event_id):
    events_col.delete_one({"_id": ObjectId(event_id)})
    attendance_col.delete_many({"event_id": event_id})
    flash("Event deleted.", "info")
    return redirect(url_for("events"))

# ═══════════════════════════════════════════════════════════════════════════════
#  ATTENDANCE
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/attendance")
@login_required
def attendance():
    all_events  = list_to_dict(list(events_col.find().sort("date", -1)))
    all_clubs   = list_to_dict(list(clubs_col.find()))
    for ev in all_events:
        club = clubs_col.find_one({"_id": ObjectId(ev["club_id"])}) if ev.get("club_id") else None
        ev["club_name"] = club["name"] if club else "—"

    selected_event_id = request.args.get("event_id", "")
    event_members = []
    selected_event = None
    existing = {}

    if selected_event_id:
        selected_event = events_col.find_one({"_id": ObjectId(selected_event_id)})
        if selected_event:
            selected_event["_id"] = str(selected_event["_id"])
            club = clubs_col.find_one({"_id": ObjectId(selected_event["club_id"])}) if selected_event.get("club_id") else None
            selected_event["club_name"] = club["name"] if club else "—"

        # get club members
        club_id = selected_event["club_id"] if selected_event else None
        if club_id:
            club_memberships = membership_col.find({"club_id": club_id})
            member_ids = [m["member_id"] for m in club_memberships]
            for mid in member_ids:
                member = members_col.find_one({"_id": ObjectId(mid)})
                if member:
                    member["_id"] = str(member["_id"])
                    event_members.append(member)
        else:
            event_members = list_to_dict(list(members_col.find()))

        # load existing attendance
        for rec in attendance_col.find({"event_id": selected_event_id}):
            existing[rec["member_id"]] = rec["status"]

    return render_template("attendance.html",
        events=all_events,
        selected_event_id=selected_event_id,
        selected_event=selected_event,
        event_members=event_members,
        existing=existing
    )

@app.route("/attendance/save", methods=["POST"])
@admin_required
def save_attendance():
    event_id = request.form.get("event_id", "")
    member_ids_raw = request.form.getlist("member_ids")

    for mid in member_ids_raw:
        status = request.form.get(f"status_{mid}", "Absent")
        existing = attendance_col.find_one({"event_id": event_id, "member_id": mid})
        if existing:
            attendance_col.update_one(
                {"event_id": event_id, "member_id": mid},
                {"$set": {"status": status, "updated_at": datetime.utcnow()}}
            )
        else:
            attendance_col.insert_one({
                "event_id": event_id, "member_id": mid,
                "status": status, "marked_at": datetime.utcnow()
            })

    flash("Attendance saved successfully.", "success")
    return redirect(url_for("attendance", event_id=event_id))

# ═══════════════════════════════════════════════════════════════════════════════
#  FEES
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/fees")
@login_required
def fees():
    all_members = list_to_dict(list(members_col.find().sort("name", 1)))
    all_clubs   = list_to_dict(list(clubs_col.find().sort("name", 1)))

    filter_status = request.args.get("status", "")
    filter_member = request.args.get("member_id", "")
    query = {}
    if filter_status:
        query["status"] = filter_status
    if filter_member:
        query["member_id"] = filter_member

    all_fees = list_to_dict(list(fees_col.find(query).sort("due_date", -1)))
    for f in all_fees:
        member = members_col.find_one({"_id": ObjectId(f["member_id"])}) if f.get("member_id") else None
        club   = clubs_col.find_one({"_id": ObjectId(f["club_id"])})   if f.get("club_id")   else None
        f["member_name"] = member["name"] if member else "Unknown"
        f["club_name"]   = club["name"]   if club   else "—"

    total_paid   = sum(f.get("amount", 0) for f in all_fees if f.get("status") == "Paid")
    total_unpaid = sum(f.get("amount", 0) for f in all_fees if f.get("status") == "Unpaid")

    return render_template("fees.html",
        fees=all_fees, members=all_members, clubs=all_clubs,
        filter_status=filter_status, filter_member=filter_member,
        total_paid=total_paid, total_unpaid=total_unpaid
    )

@app.route("/fees/add", methods=["POST"])
@admin_required
def add_fee():
    member_id  = request.form.get("member_id", "")
    club_id    = request.form.get("club_id", "")
    amount     = float(request.form.get("amount", 0))
    fee_type   = request.form.get("fee_type", "Membership Fee")
    due_date   = request.form.get("due_date", "")
    status     = request.form.get("status", "Unpaid")
    notes      = request.form.get("notes", "")

    fees_col.insert_one({
        "member_id": member_id, "club_id": club_id,
        "amount": amount, "fee_type": fee_type,
        "due_date": due_date, "status": status,
        "notes": notes, "created_at": datetime.utcnow(),
        "paid_at": datetime.utcnow() if status == "Paid" else None
    })
    flash("Fee record added.", "success")
    return redirect(url_for("fees"))

@app.route("/fees/update_status/<fee_id>", methods=["POST"])
@admin_required
def update_fee_status(fee_id):
    new_status = request.form.get("status", "Paid")
    update = {"status": new_status}
    if new_status == "Paid":
        update["paid_at"] = datetime.utcnow()
    fees_col.update_one({"_id": ObjectId(fee_id)}, {"$set": update})
    flash("Fee status updated.", "success")
    return redirect(url_for("fees"))

@app.route("/fees/delete/<fee_id>")
@admin_required
def delete_fee(fee_id):
    fees_col.delete_one({"_id": ObjectId(fee_id)})
    flash("Fee record deleted.", "info")
    return redirect(url_for("fees"))

# ═══════════════════════════════════════════════════════════════════════════════
#  API endpoints (JSON) for dynamic frontend
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/api/members_by_club/<club_id>")
@login_required
def api_members_by_club(club_id):
    memberships = list(membership_col.find({"club_id": club_id}))
    result = []
    for m in memberships:
        member = members_col.find_one({"_id": ObjectId(m["member_id"])})
        if member:
            result.append({"id": str(member["_id"]), "name": member["name"]})
    return jsonify(result)

if __name__ == "__main__":
    app.run(debug=True, port=5000)
