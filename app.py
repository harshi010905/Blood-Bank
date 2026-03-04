from flask import Flask
import os
from flask import render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import json
from datetime import datetime, timedelta, timezone
from functools import wraps
import re
import csv
from flask import Response
from flask import g
from datetime import datetime, timedelta, timezone
from datetime import datetime, timedelta, timezone

app = Flask(__name__)
app.secret_key = 'don_ko_pakadna_mushkil_nahi_na_mumkin_hai'  # Change this in production

# Directory for JSON database files
DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
os.makedirs(DATA_DIR, exist_ok=True)

# Auto-create data files with sample data if missing
SAMPLE_DATA = {
    'users.json': [
        {"id": 1, "username": "bank_central", "password": "...", "role": "blood_bank", "name": "Central Blood Bank", "district": "Guntur", "area": "Main Street", "zip_code": "522001", "contact": "9876543210", "email": "bank@bloodlink.com", "active": True},
        {"id": 2, "username": "hospital_city", "password": "...", "role": "hospital", "name": "City Hospital", "district": "Guntur", "area": "Hospital Road", "zip_code": "522002", "contact": "9876543211", "email": "hospital@bloodlink.com", "active": True},
        {"id": 3, "username": "dr_smith", "password": "...", "role": "doctor", "name": "Dr. Smith", "specialization": "Hematology", "contact": "9876543212", "email": "drsmith@bloodlink.com", "active": True},
        {"id": 4, "username": "donor_jane", "password": "...", "role": "donor", "name": "Jane Doe", "blood_group": "A+", "district": "Guntur", "area": "Green Park", "zip_code": "522003", "availability": True, "contact": "9876543213", "email": "jane@bloodlink.com", "active": True}
    ],
    'inventory.json': [
        {"entity_id": 1, "entity_type": "blood_bank", "A+": 10, "A-": 5, "B+": 8, "B-": 2, "O+": 12, "O-": 3, "AB+": 4, "AB-": 1},
        {"entity_id": 2, "entity_type": "hospital", "A+": 3, "A-": 1, "B+": 2, "B-": 0, "O+": 5, "O-": 1, "AB+": 0, "AB-": 0}
    ],
    'requirements.json': [],
    'messages.json': [],
    'articles.json': [],
    'camps.json': []
}
for fname, data in SAMPLE_DATA.items():
    fpath = os.path.join(DATA_DIR, fname)
    if not os.path.exists(fpath):
        with open(fpath, 'w') as f:
            json.dump(data, f, indent=2)

# Blueprint registration (to be added)
# from auth import auth_bp
# app.register_blueprint(auth_bp)

USERS_FILE = os.path.join(DATA_DIR, 'users.json')

def load_users():
    with open(USERS_FILE, 'r') as f:
        return json.load(f)

def save_users(users):
    with open(USERS_FILE, 'w') as f:
        json.dump(users, f, indent=2)

def get_user_by_username(username):
    users = load_users()
    for user in users:
        if user['username'] == username:
            return user
    return None

def get_next_user_id():
    users = load_users()
    return max((u['id'] for u in users), default=0) + 1

def is_profile_complete(user):
    if user['role'] == 'donor':
        required = ['name', 'blood_group', 'district', 'area', 'zip_code', 'contact']
    elif user['role'] in ['blood_bank', 'hospital']:
        required = ['name', 'district', 'area', 'zip_code', 'contact']
    elif user['role'] == 'doctor':
        required = ['name', 'specialization', 'contact']
    else:
        return True
    return all(user.get(f) for f in required)

# Remove the require_profile_complete decorator and its registration
# Add a before_request function
@app.before_request
def enforce_profile_complete():
    allowed_endpoints = ['profile', 'logout', 'static', 'login', 'register', 'home']
    if 'user' in session:
        user = get_user_by_username(session['user']['username'])
        if user and not is_profile_complete(user):
            if request.endpoint not in allowed_endpoints:
                flash('Please complete your profile details before using the system.')
                return redirect(url_for('profile'))

@app.before_request
def add_unread_count():
    g.unread_count = 0
    if 'user' in session:
        user = get_user_by_username(session['user']['username'])
        messages_file = os.path.join(DATA_DIR, 'messages.json')
        with open(messages_file, 'r') as f:
            all_msgs = json.load(f)
        # Only count messages as unread if user id is in 'to' and not in 'read_by'
        g.unread_count = sum(1 for msg in all_msgs if user['id'] in msg['to'] and user['id'] not in msg.get('read_by', []))

# Patch render_template to always include unread_count
from flask import render_template as flask_render_template

def render_template(*args, **kwargs):
    if 'unread_count' not in kwargs:
        from flask import g
        kwargs['unread_count'] = getattr(g, 'unread_count', 0)
    return flask_render_template(*args, **kwargs)

def is_strong_password(password):
    # At least 8 chars, one lowercase, one uppercase, one digit, one special char
    return bool(re.match(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^\w\s]).{8,}$', password))

def get_main_feature_url(user):
    if user['role'] == 'hospital':
        return url_for('requirements')
    elif user['role'] == 'doctor':
        return url_for('requirements')
    elif user['role'] == 'blood_bank':
        return url_for('inventory')
    elif user['role'] == 'donor':
        return url_for('donor_dashboard')
    return url_for('home')

@app.route('/')
def home():
    # Calculate stats
    users = load_users()
    banks = [u for u in users if u['role'] == 'blood_bank']
    donors = [u for u in users if u['role'] == 'donor']
    inventory_file = os.path.join(DATA_DIR, 'inventory.json')
    with open(inventory_file, 'r') as f:
        inventory = json.load(f)
    total_units = sum(sum(inv.get(bg, 0) for bg in ['A+', 'A-', 'B+', 'B-', 'O+', 'O-', 'AB+', 'AB-']) for inv in inventory)
    camps_file = os.path.join(DATA_DIR, 'camps.json')
    try:
        with open(camps_file, 'r') as f:
            camps = json.load(f)
    except FileNotFoundError:
        camps = []
    stats = {
        'banks': len(banks),
        'units': total_units,
        'camps': len(camps),
        'donors': len(donors)
    }
    import datetime
    year = datetime.datetime.now().year
    return render_template('home.html', stats=stats, year=year)

@app.route('/register', methods=['GET', 'POST'])
def register():
    error = None
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        role = request.form['role']
        if get_user_by_username(username):
            error = 'Username already exists. Choose another.'
        elif not is_strong_password(password):
            error = 'Password must be at least 8 characters, include a number, a lowercase and uppercase letter, and a special character.'
        if error:
            return render_template('register.html', error=error)
        user = {
            'id': get_next_user_id(),
            'username': username,
            'password': generate_password_hash(password),
            'role': role
        }
        users = load_users()
        users.append(user)
        save_users(users)
        session['user'] = {'id': user['id'], 'username': user['username'], 'role': user['role'], 'name': user.get('name', user['username'])}
        flash('Registration successful! Please complete your profile details.')
        return redirect(url_for('profile'))
    return render_template('register.html', error=error)

# Update login to set last_login and check active status
@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = get_user_by_username(username)
        if user and check_password_hash(user['password'], password):
            if user.get('active', True) is False:
                error = 'Your account is deactivated. Contact admin.'
                return render_template('login.html', error=error)
            user['last_login'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            users = load_users()
            for i, u in enumerate(users):
                if u['id'] == user['id']:
                    users[i] = user
                    break
            save_users(users)
            session['user'] = {'id': user['id'], 'username': user['username'], 'role': user['role'], 'name': user.get('name', user['username'])}
            return redirect(get_main_feature_url(user))
        else:
            error = 'Invalid username or password.'
    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    session.pop('user', None)
    flash('Logged out successfully.')
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    return redirect(url_for('profile'))

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user' not in session:
        return redirect(url_for('login'))
    user = get_user_by_username(session['user']['username'])
    error = None
    edit_mode = request.args.get('edit') or not is_profile_complete(user)
    donations = []
    banks = [u for u in load_users() if u['role'] == 'blood_bank']
    from datetime import datetime, timedelta
    today = datetime.now().strftime('%Y-%m-%d')
    if user['role'] == 'donor':
        donations_file = os.path.join(DATA_DIR, 'donations.json')
        requests_file = os.path.join(DATA_DIR, 'donation_requests.json')
        try:
            with open(donations_file, 'r') as f:
                all_donations = json.load(f)
        except FileNotFoundError:
            all_donations = []
        donations = [d for d in all_donations if d['donor_id'] == user['id']]
        # Handle donation form
        if request.method == 'POST' and request.form.get('donate_blood'):
            component = request.form['donation_component']
            # Find last donation of this component
            last = None
            for d in sorted(donations, key=lambda x: x['date'], reverse=True):
                if d['component'] == component:
                    last = d
                    break
            gap_days = {'Whole Blood': 56, 'Plasma': 28, 'Platelets': 7}
            min_gap = gap_days.get(component, 56)
            can_donate = True
            if last:
                last_date = datetime.strptime(last['date'], '%Y-%m-%d')
                this_date = datetime.strptime(request.form['donation_date'], '%Y-%m-%d')
                days_since = (this_date - last_date).days
                if days_since < min_gap:
                    can_donate = False
                    next_date = (last_date + timedelta(days=min_gap)).strftime('%Y-%m-%d')
                    flash(f'You must wait at least {min_gap} days between {component.lower()} donations. Next eligible date: {next_date}', 'danger')
            if can_donate:
                # Add to donation_requests.json instead of donations.json
                try:
                    with open(requests_file, 'r') as f:
                        all_requests = json.load(f)
                except FileNotFoundError:
                    all_requests = []
                new_request = {
                    'donor_id': user['id'],
                    'donor_name': user['name'],
                    'date': request.form['donation_date'] or today,
                    'location': request.form['donation_location'],
                    'units': 1,
                    'component': component,
                    'camp_or_hospital': request.form['donation_location'],
                    'status': 'pending'
                }
                all_requests.append(new_request)
                with open(requests_file, 'w') as f:
                    json.dump(all_requests, f, indent=2)
                flash('Donation request sent to hospital. Awaiting approval.')
                return redirect(url_for('profile'))
    if request.method == 'POST' and not request.form.get('donate_blood'):
        # Validate fields
        name = request.form['name'].strip()
        email = request.form['email'].strip()
        email_regex = r'^[\w\.-]+@[\w\.-]+\.\w{2,}$'
        if not name:
            error = 'Name is required.'
        elif not re.match(email_regex, email):
            error = 'Invalid email address.'
        elif user['role'] == 'donor':
            blood_group = request.form['blood_group']
            district = request.form['district']
            area = request.form['area'].strip()
            zip_code = request.form['zip_code'].strip()
            contact = request.form['contact'].strip()
            if blood_group not in ['A+', 'A-', 'B+', 'B-', 'O+', 'O-', 'AB+', 'AB-']:
                error = 'Invalid blood group.'
            elif district not in ['Anantapur', 'Chittoor', 'East Godavari', 'Guntur', 'Krishna', 'Kurnool', 'Prakasam', 'Nellore', 'Srikakulam', 'Visakhapatnam', 'Vizianagaram', 'West Godavari', 'YSR Kadapa']:
                error = 'Invalid district.'
            elif not area:
                error = 'Area is required.'
            elif not zip_code.isdigit() or len(zip_code) != 6:
                error = 'Zip code must be 6 digits.'
            elif not re.match(r'^[6-9][0-9]{9}$', contact):
                error = 'Contact must be a valid 10-digit Indian mobile number.'
        elif user['role'] in ['blood_bank', 'hospital']:
            district = request.form['district']
            area = request.form['area'].strip()
            zip_code = request.form['zip_code'].strip()
            contact = request.form['contact'].strip()
            if district not in ['Anantapur', 'Chittoor', 'East Godavari', 'Guntur', 'Krishna', 'Kurnool', 'Prakasam', 'Nellore', 'Srikakulam', 'Visakhapatnam', 'Vizianagaram', 'West Godavari', 'YSR Kadapa']:
                error = 'Invalid district.'
            elif not area:
                error = 'Area is required.'
            elif not zip_code.isdigit() or len(zip_code) != 6:
                error = 'Zip code must be 6 digits.'
            elif not re.match(r'^[6-9][0-9]{9}$', contact):
                error = 'Contact must be a valid 10-digit Indian mobile number.'
        elif user['role'] == 'doctor':
            specialization = request.form['specialization']
            contact = request.form['contact'].strip()
            if specialization not in ['General Medicine', 'Hematology', 'Pathology', 'Transfusion Medicine', 'Pediatrics', 'Surgery', 'Other']:
                error = 'Invalid specialization.'
            elif not re.match(r'^[6-9][0-9]{9}$', contact):
                error = 'Contact must be a valid 10-digit Indian mobile number.'
        if error:
            return render_template('profile.html', user=user, error=error, request=request, donations=donations, banks=banks, today=today)
        # Update editable fields
        user['name'] = name
        user['email'] = email
        if user['role'] == 'donor':
            user['blood_group'] = blood_group
            user['district'] = district
            user['area'] = area
            user['zip_code'] = zip_code
            user['contact'] = contact
            user['availability'] = request.form['availability'] == 'true'
        elif user['role'] in ['blood_bank', 'hospital']:
            user['district'] = district
            user['area'] = area
            user['zip_code'] = zip_code
            user['contact'] = contact
        elif user['role'] == 'doctor':
            user['specialization'] = specialization
            user['contact'] = contact
        # Save changes
        users = load_users()
        for i, u in enumerate(users):
            if u['id'] == user['id']:
                users[i] = user
                break
        save_users(users)
        session['user']['name'] = user['name']
        flash('Profile updated successfully.')
        return redirect(url_for('profile'))
    return render_template('profile.html', user=user, error=error, request=request, donations=donations, banks=banks, today=today)

@app.route('/search/donors')
def search_donors():
    donors = None
    if request.args:
        blood_group = request.args.get('blood_group', '').strip()
        district = request.args.get('district', '').strip()
        area = request.args.get('area', '').strip()
        zip_code = request.args.get('zip_code', '').strip()
        donors = [u for u in load_users() if u['role'] == 'donor']
        if blood_group:
            donors = [d for d in donors if d.get('blood_group', '').lower() == blood_group.lower()]
        if district:
            donors = [d for d in donors if d.get('district', '').lower() == district.lower()]
        if area:
            donors = [d for d in donors if d.get('area', '').lower() == area.lower()]
        if zip_code:
            donors = [d for d in donors if d.get('zip_code', '').lower() == zip_code.lower()]
    return render_template('search_donors.html', donors=donors)

@app.route('/search/blood_banks')
def search_blood_banks():
    banks = None
    if request.args:
        blood_group = request.args.get('blood_group', '').strip()
        district = request.args.get('district', '').strip()
        area = request.args.get('area', '').strip()
        zip_code = request.args.get('zip_code', '').strip()
        users = load_users()
        inventory_file = os.path.join(DATA_DIR, 'inventory.json')
        with open(inventory_file, 'r') as f:
            inventory = json.load(f)
        banks = [u for u in users if u['role'] == 'blood_bank']
        results = []
        for bank in banks:
            match = True
            if district and bank.get('district', '').lower() != district.lower():
                match = False
            if area and bank.get('area', '').lower() != area.lower():
                match = False
            if zip_code and bank.get('zip_code', '').lower() != zip_code.lower():
                match = False
            if match:
                inv = next((i for i in inventory if i['entity_id'] == bank['id']), None)
                units = inv.get(blood_group, 0) if inv and blood_group else (inv if inv else {})
                results.append({
                    'name': bank['name'],
                    'district': bank['district'],
                    'area': bank['area'],
                    'zip_code': bank['zip_code'],
                    'contact': bank['contact'],
                    'units': units if isinstance(units, int) else ''
                })
        banks = results
    return render_template('search_blood_banks.html', banks=banks)

def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user' not in session:
                return redirect(url_for('login'))
            user = get_user_by_username(session['user']['username'])
            if user['role'] not in roles:
                flash('You do not have permission to access this page.')
                return redirect(url_for('home')) # Changed from dashboard to home
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@app.route('/inventory', methods=['GET', 'POST'])
@role_required('blood_bank', 'hospital')
def inventory():
    user = get_user_by_username(session['user']['username'])
    inventory_file = os.path.join(DATA_DIR, 'inventory.json')
    with open(inventory_file, 'r') as f:
        inventory = json.load(f)
    inv = next((i for i in inventory if i['entity_id'] == user['id']), None)
    blood_groups = ['A+', 'A-', 'B+', 'B-', 'O+', 'O-', 'AB+', 'AB-']
    if request.method == 'POST':
        if not inv:
            inv = {'entity_id': user['id'], 'entity_type': user['role']}
            inventory.append(inv)
        for bg in blood_groups:
            inv[bg] = int(request.form.get(bg, 0))
        # Save inventory
        for i, item in enumerate(inventory):
            if item['entity_id'] == user['id']:
                inventory[i] = inv
                break
        else:
            inventory.append(inv)
        with open(inventory_file, 'w') as f:
            json.dump(inventory, f, indent=2)
        flash('Inventory updated successfully.')
    return render_template('inventory.html', inventory=inv or {}, blood_groups=blood_groups)

# Update /requirements to implement smart matchmaking
@app.route('/requirements', methods=['GET', 'POST'])
@role_required('hospital', 'doctor', 'blood_bank', 'admin')
def requirements():
    user = get_user_by_username(session['user']['username'])
    requirements_file = os.path.join(DATA_DIR, 'requirements.json')
    with open(requirements_file, 'r') as f:
        requirements = json.load(f)
    inventory = None
    if user['role'] in ['blood_bank', 'hospital']:
        inventory_file = os.path.join(DATA_DIR, 'inventory.json')
        with open(inventory_file, 'r') as f:
            all_inventory = json.load(f)
        inv = next((i for i in all_inventory if i['entity_id'] == user['id']), None)
        inventory = inv if inv else {}
    if user['role'] in ['hospital', 'doctor', 'admin'] and request.method == 'POST':
        new_req = {
            'id': max([r['id'] for r in requirements], default=0) + 1,
            'posted_by': user['id'],
            'blood_group': request.form['blood_group'],
            'units': int(request.form['units']),
            'type': request.form['type'],
            'district': request.form['district'],
            'area': request.form['area'],
            'contact': request.form['contact'],
            'date': datetime.now(timezone.utc).isoformat(sep=' ', timespec='seconds')
        }
        requirements.append(new_req)
        with open(requirements_file, 'w') as f:
            json.dump(requirements, f, indent=2)
        flash('Blood requirement posted!')
    # Both hospitals and blood banks see all unfulfilled requirements
    for req in requirements:
        req['fulfilled'] = bool(req.get('fulfilled_by'))
    open_reqs = [r for r in requirements if not r.get('fulfilled_by')]
    # Filtering logic
    blood_group = request.args.get('blood_group', '').strip()
    district = request.args.get('district', '').strip()
    req_type = request.args.get('type', '').strip()
    if blood_group:
        open_reqs = [r for r in open_reqs if r['blood_group'] == blood_group]
    if district:
        open_reqs = [r for r in open_reqs if r['district'] == district]
    if req_type:
        open_reqs = [r for r in open_reqs if r['type'] == req_type]
    return render_template('requirements.html', requirements=open_reqs, user=user, inventory=inventory)

@app.route('/fulfill_requirement', methods=['POST'])
@role_required('blood_bank', 'hospital')
def fulfill_requirement():
    user = get_user_by_username(session['user']['username'])
    req_id = int(request.form['requirement_id'])
    requirements_file = os.path.join(DATA_DIR, 'requirements.json')
    with open(requirements_file, 'r') as f:
        requirements = json.load(f)
    req = next((r for r in requirements if r['id'] == req_id), None)
    if not req or req.get('fulfilled_by'):
        flash('Requirement not found or already fulfilled.')
        return redirect(url_for('requirements'))
    inventory_file = os.path.join(DATA_DIR, 'inventory.json')
    with open(inventory_file, 'r') as f:
        all_inventory = json.load(f)
    inv = next((i for i in all_inventory if i['entity_id'] == user['id']), None)
    if not inv or req['blood_group'] not in inv or inv[req['blood_group']] < req['units']:
        flash('Not enough units in inventory.')
        return redirect(url_for('requirements'))
    # Decrement inventory
    inv[req['blood_group']] -= req['units']
    with open(inventory_file, 'w') as f:
        json.dump(all_inventory, f, indent=2)
    # Mark requirement as fulfilled
    req['fulfilled_by'] = user['id']
    with open(requirements_file, 'w') as f:
        json.dump(requirements, f, indent=2)
    flash('Requirement fulfilled and inventory updated!')
    return redirect(url_for('requirements'))

@app.route('/requirements/view')
def view_requirements():
    requirements_file = os.path.join(DATA_DIR, 'requirements.json')
    with open(requirements_file, 'r') as f:
        requirements = json.load(f)
    today = datetime.now().strftime('%Y-%m-%d')
    todays_reqs = [r for r in requirements if r['date'] == today]
    return render_template('requirements.html', requirements=todays_reqs)

@app.route('/donor_register', methods=['GET', 'POST'])
def donor_register():
    error = None
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        email = request.form['email']
        name = request.form['name']
        blood_group = request.form['blood_group']
        district = request.form['district']
        contact = request.form['contact']
        if get_user_by_username(username):
            error = 'Username already exists.'
        if error:
            return render_template('donor_register.html', error=error)
        users = load_users()
        new_user = {
            'id': get_next_user_id(),
            'username': username,
            'password': generate_password_hash(password),
            'role': 'donor',
            'name': name,
            'blood_group': blood_group,
            'district': district,
            'contact': contact,
            'email': email,
            'availability': True,
            'active': True
        }
        users.append(new_user)
        save_users(users)
        session['user'] = {'id': new_user['id'], 'username': new_user['username'], 'role': 'donor', 'name': new_user['name']}
        flash('Registration successful!')
        return redirect(url_for('donor_dashboard'))
    return render_template('donor_register.html', error=error)

@app.route('/donor_login', methods=['GET', 'POST'])
def donor_login():
    error = None
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = get_user_by_username(username)
        if user and user['role'] == 'donor' and check_password_hash(user['password'], password):
            session['user'] = {'id': user['id'], 'username': user['username'], 'role': 'donor', 'name': user['name']}
            return redirect(url_for('donor_dashboard'))
        else:
            error = 'Invalid credentials.'
    return render_template('donor_login.html', error=error)

@app.route('/donor_dashboard')
@role_required('donor')
def donor_dashboard():
    user = get_user_by_username(session['user']['username'])
    donations_file = os.path.join(DATA_DIR, 'donations.json')
    try:
        with open(donations_file, 'r') as f:
            donations = json.load(f)
    except FileNotFoundError:
        donations = []
    my_donations = [d for d in donations if d['donor_id'] == user['id']]
    return render_template('donor_dashboard.html', user=user, donations=my_donations)

@app.route('/public_search')
def public_search():
    users = load_users()
    banks = [u for u in users if u['role'] == 'blood_bank']
    inventory_file = os.path.join(DATA_DIR, 'inventory.json')
    with open(inventory_file, 'r') as f:
        inventory = json.load(f)
    blood_group = request.args.get('blood_group', '').strip()
    district = request.args.get('district', '').strip()
    results = []
    for bank in banks:
        inv = next((i for i in inventory if i['entity_id'] == bank['id']), None)
        if not inv:
            continue
        if blood_group and inv.get(blood_group, 0) == 0:
            continue
        if district and bank.get('district', '').lower() != district.lower():
            continue
        if blood_group:
            inventory_dict = {blood_group: inv.get(blood_group, 0)}
        else:
            inventory_dict = {bg: inv.get(bg, 0) for bg in ['A+', 'A-', 'B+', 'B-', 'O+', 'O-', 'AB+', 'AB-']}
        results.append({
            'name': bank['name'],
            'district': bank['district'],
            'area': bank['area'],
            'zip_code': bank['zip_code'],
            'contact': bank['contact'],
            'email': bank.get('email', ''),
            'inventory': inventory_dict
        })
    return render_template('public_search.html', results=results, blood_group=blood_group, district=district)

@app.route('/public_directory')
def public_directory():
    users = load_users()
    name_filter = request.args.get('name', '').strip().lower()
    type_filter = request.args.get('type', '').strip()
    district_filter = request.args.get('district', '').strip()
    entities = [u for u in users if u['role'] in ['blood_bank', 'hospital']]
    if name_filter:
        entities = [e for e in entities if name_filter in e['name'].lower()]
    if type_filter:
        entities = [e for e in entities if e['role'] == type_filter]
    if district_filter:
        entities = [e for e in entities if e['district'] == district_filter]
    entities = sorted(entities, key=lambda x: x['name'].lower())
    districts = sorted(set(e['district'] for e in users if e.get('district')))
    return render_template('public_directory.html', banks=entities, name_filter=name_filter, type_filter=type_filter, district_filter=district_filter, districts=districts)

@app.route('/donation_history')
def donation_history():
    return redirect(url_for('profile'))

if __name__ == '__main__':
    app.run(debug=True) 