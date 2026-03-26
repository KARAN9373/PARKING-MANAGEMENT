from flask import Flask, render_template, request, redirect, session, url_for
import os
import re

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'

USER_FILE = 'users.dat'  # Stores users as: name,aadhar,dob,gender,password
VOTE_FILE = 'votes.dat'  # Stores votes as: aadhar,party

# Utility Functions

def load_users():
    if not os.path.exists(USER_FILE):
        return []
    with open(USER_FILE, 'r') as f:
        lines = f.readlines()
    users = []
    for line in lines:
        parts = line.strip().split(',')
        if len(parts) == 5:
            users.append({
                'name': parts[0],
                'aadhar': parts[1],
                'dob': parts[2],
                'gender': parts[3],
                'password': parts[4]
            })
    return users

def save_user(user):
    # Always save using comma delimiter
    line = f"{user['name']},{user['aadhar']},{user['dob']},{user['gender']},{user['password']}\n"
    with open(USER_FILE, 'a') as f:
        f.write(line)

def load_votes():
    if not os.path.exists(VOTE_FILE):
        return []
    with open(VOTE_FILE, 'r') as f:
        lines = f.readlines()
    votes = []
    for line in lines:
        parts = line.strip().split(',')
        if len(parts) == 2:
            votes.append({'aadhar': parts[0], 'party': parts[1]})
    return votes

def save_vote(vote):
    with open(VOTE_FILE, 'a') as f:
        f.write(f"{vote['aadhar']},{vote['party']}\n")

def is_valid_aadhar(aadhar):
    return bool(re.fullmatch(r'\d{12}', aadhar))

def aadhar_exists(aadhar):
    users = load_users()
    return any(u['aadhar'] == aadhar for u in users)

def last4_matches(aadhar_last4, password):
    users = load_users()
    for u in users:
        if u['aadhar'][-4:] == aadhar_last4 and u['password'] == password:
            return u
    return None

def has_voted(aadhar):
    votes = load_votes()
    return any(v['aadhar'] == aadhar for v in votes)

# Routes

@app.route('/')
def home():
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    error = None
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        aadhar = request.form.get('aadhar', '').strip()
        dob = request.form.get('dob', '').strip()
        gender = request.form.get('gender', '').strip()
        password = request.form.get('password', '').strip()

        if not name or not aadhar or not dob or not gender or not password:
            error = 'Please fill all fields.'
        elif not is_valid_aadhar(aadhar):
            error = 'Aadhar must be exactly 12 digits.'
        elif gender not in ['M', 'F', 'Other']:
            error = 'Invalid gender selection.'
        elif aadhar_exists(aadhar):
            error = 'Aadhar already registered.'
        else:
            save_user({
                'name': name,
                'aadhar': aadhar,
                'dob': dob,
                'gender': gender,
                'password': password
            })
            return redirect(url_for('login'))
    return render_template('register.html', error=error)

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    user = None  # Initialize user outside the if block
    if request.method == 'POST':
        aadhar_last4 = request.form.get('aadhar_last4', '').strip()
        password = request.form.get('password', '').strip()

        if len(aadhar_last4) != 4 or not aadhar_last4.isdigit():
            error = 'Enter exactly last 4 digits of Aadhar.'
        else:
            user = last4_matches(aadhar_last4, password)

        if user:
            session['user'] = user
            return redirect(url_for('dashboard'))
        else:
            error = 'Invalid credentials.'
    
    return render_template('login.html', error=error)

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect('/login')
    print("USER IN SESSION:", session['user'])  # Debug
    return render_template('dashboard.html', user=session['user'])

@app.route('/cast_vote', methods=['GET', 'POST'])
def cast_vote():
    if 'user' not in session:
        return redirect(url_for('login'))
    user = session['user']

    parties = ['Bharatiya Janata Party', 'Indian National Congress', 'Aam Aadmi Party', 'Bahujan Samaj Party']

    # Map party names to logo filenames in static
    party_logos = {
        'Bharatiya Janata Party': 'bjp.png',
        'Indian National Congress': 'congress.png',
        'Aam Aadmi Party': 'aap.png',
        'Bahujan Samaj Party': 'bsp.png'
    }

    if request.method == 'POST':
        party = request.form.get('party')
        if not party or party not in parties:
            error = 'Please select a valid party.'
            return render_template('cast_vote.html', user=user, parties=parties, party_logos=party_logos, error=error)
        if has_voted(user['aadhar']):
            error = 'You have already voted.'
            return render_template('cast_vote.html', user=user, parties=parties, party_logos=party_logos, error=error)
        save_vote({'aadhar': user['aadhar'], 'party': party})
        return redirect(url_for('thank_you'))

    return render_template('cast_vote.html', user=user, parties=parties, party_logos=party_logos)

@app.route('/thank_you')
def thank_you():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('thank_you.html')

@app.route('/my_vote')
def my_vote():
    if 'user' not in session:
        return redirect(url_for('login'))
    user = session['user']
    votes = load_votes()
    vote = next((v for v in votes if v['aadhar'] == user['aadhar']), None)
    return render_template('my_vote.html', vote=vote, user=user)

@app.route('/view_all_votes')
def view_all_votes():
    if 'user' not in session:
        return redirect(url_for('login'))
    votes = load_votes()
    users = load_users()
    detailed_votes = []
    for vote in votes:
        u = next((user for user in users if user['aadhar'] == vote['aadhar']), None)
        if u:
            detailed_votes.append({
                'name': u['name'],
                'aadhar_last4': u['aadhar'][-4:],
                'party': vote['party']
            })
    return render_template('view_all_votes.html', votes=detailed_votes)

@app.route('/total_votes')
def total_votes():
    if 'user' not in session:
        return redirect(url_for('login'))

    parties = ['Bharatiya Janata Party', 'Indian National Congress', 'Aam Aadmi Party', 'Bahujan Samaj Party']
    party_logos = {
        'Bharatiya Janata Party': 'bjp.png',
        'Indian National Congress': 'congress.png',
        'Aam Aadmi Party': 'aap.png',
        'Bahujan Samaj Party': 'bsp.png'
    }

    votes = load_votes()
    count = {party: 0 for party in parties}
    for v in votes:
        if v['party'] in count:
            count[v['party']] += 1

    return render_template('total_votes.html', count=count, party_logos=party_logos)

@app.route('/logout', methods=['POST', 'GET'])
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=False,port=6004)
