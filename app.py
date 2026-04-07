from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from datetime import datetime
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///voting.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'


# ─── Models ───────────────────────────────────────────────────────────────────

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    registered_at = db.Column(db.DateTime, default=datetime.utcnow)
    vote = db.relationship('Vote', backref='voter', uselist=False)

    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')

    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)

    @property
    def has_voted(self):
        return self.vote is not None


class Candidate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    party = db.Column(db.String(120), nullable=False)
    bio = db.Column(db.Text, default='')
    symbol = db.Column(db.String(10), default='🗳️')
    added_at = db.Column(db.DateTime, default=datetime.utcnow)
    votes = db.relationship('Vote', backref='candidate', lazy=True)

    @property
    def vote_count(self):
        return len(self.votes)


class Vote(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), unique=True, nullable=False)
    candidate_id = db.Column(db.Integer, db.ForeignKey('candidate.id'), nullable=False)
    voted_at = db.Column(db.DateTime, default=datetime.utcnow)


class ElectionSettings(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    election_name = db.Column(db.String(200), default='General Election 2025')
    voting_open = db.Column(db.Boolean, default=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ─── Helpers ──────────────────────────────────────────────────────────────────

def get_settings():
    s = ElectionSettings.query.first()
    if not s:
        s = ElectionSettings()
        db.session.add(s)
        db.session.commit()
    return s

def total_votes():
    return Vote.query.count()

def total_voters():
    return User.query.filter_by(is_admin=False).count()


# ─── Auth Routes ──────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return redirect(url_for('dashboard') if current_user.is_authenticated else url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        if not all([username, email, password, confirm]):
            flash('All fields are required.', 'error')
        elif password != confirm:
            flash('Passwords do not match.', 'error')
        elif len(password) < 6:
            flash('Password must be at least 6 characters.', 'error')
        elif User.query.filter_by(username=username).first():
            flash('Username already taken.', 'error')
        elif User.query.filter_by(email=email).first():
            flash('Email already registered.', 'error')
        else:
            user = User(username=username, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash('Account created! Please log in.', 'success')
            return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        identifier = request.form.get('identifier', '').strip()
        password = request.form.get('password', '')
        user = User.query.filter(
            (User.username == identifier) | (User.email == identifier.lower())
        ).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('admin_dashboard') if user.is_admin else url_for('dashboard'))
        flash('Invalid credentials. Please try again.', 'error')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))


# ─── Voter Routes ──────────────────────────────────────────────────────────────

@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.is_admin:
        return redirect(url_for('admin_dashboard'))
    settings = get_settings()
    candidates = Candidate.query.all()
    tv = total_votes()
    return render_template('dashboard.html', candidates=candidates, settings=settings, total_votes=tv)

@app.route('/vote', methods=['POST'])
@login_required
def cast_vote():
    if current_user.is_admin:
        flash('Admins cannot vote.', 'error')
        return redirect(url_for('admin_dashboard'))

    settings = get_settings()
    if not settings.voting_open:
        flash('Voting is currently closed.', 'error')
        return redirect(url_for('dashboard'))

    if current_user.has_voted:
        flash('You have already cast your vote.', 'error')
        return redirect(url_for('dashboard'))

    candidate_id = request.form.get('candidate_id')
    candidate = Candidate.query.get(candidate_id)
    if not candidate:
        flash('Invalid candidate.', 'error')
        return redirect(url_for('dashboard'))

    vote = Vote(user_id=current_user.id, candidate_id=candidate.id)
    db.session.add(vote)
    db.session.commit()
    flash(f'Your vote for {candidate.name} has been recorded!', 'success')
    return redirect(url_for('results'))

@app.route('/results')
@login_required
def results():
    candidates = Candidate.query.all()
    tv = total_votes()
    settings = get_settings()
    ranked = sorted(candidates, key=lambda c: c.vote_count, reverse=True)
    return render_template('results.html', candidates=ranked, total_votes=tv, settings=settings)


# ─── Admin Routes ─────────────────────────────────────────────────────────────

def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash('Admin access required.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

@app.route('/admin')
@login_required
@admin_required
def admin_dashboard():
    candidates = Candidate.query.all()
    voters = User.query.filter_by(is_admin=False).all()
    settings = get_settings()
    tv = total_votes()
    tvr = total_voters()
    participation = round((tv / tvr * 100), 1) if tvr > 0 else 0
    return render_template('admin_dashboard.html',
        candidates=candidates, voters=voters, settings=settings,
        total_votes=tv, total_voters=tvr, participation=participation)

@app.route('/admin/candidate/add', methods=['POST'])
@login_required
@admin_required
def add_candidate():
    name = request.form.get('name', '').strip()
    party = request.form.get('party', '').strip()
    bio = request.form.get('bio', '').strip()
    symbol = request.form.get('symbol', '🗳️').strip()
    if not name or not party:
        flash('Name and party are required.', 'error')
    else:
        db.session.add(Candidate(name=name, party=party, bio=bio, symbol=symbol or '🗳️'))
        db.session.commit()
        flash(f'Candidate "{name}" added.', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/candidate/delete/<int:cid>', methods=['POST'])
@login_required
@admin_required
def delete_candidate(cid):
    c = Candidate.query.get_or_404(cid)
    Vote.query.filter_by(candidate_id=cid).delete()
    db.session.delete(c)
    db.session.commit()
    flash(f'Candidate "{c.name}" removed.', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/toggle-voting', methods=['POST'])
@login_required
@admin_required
def toggle_voting():
    s = get_settings()
    s.voting_open = not s.voting_open
    s.updated_at = datetime.utcnow()
    db.session.commit()
    status = 'opened' if s.voting_open else 'closed'
    flash(f'Voting has been {status}.', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/reset-votes', methods=['POST'])
@login_required
@admin_required
def reset_votes():
    Vote.query.delete()
    db.session.commit()
    flash('All votes have been reset.', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/update-settings', methods=['POST'])
@login_required
@admin_required
def update_settings():
    s = get_settings()
    s.election_name = request.form.get('election_name', s.election_name).strip()
    s.updated_at = datetime.utcnow()
    db.session.commit()
    flash('Settings updated.', 'success')
    return redirect(url_for('admin_dashboard'))


# ─── Init ─────────────────────────────────────────────────────────────────────

def create_defaults():
    with app.app_context():
        db.create_all()
        get_settings()
        if not User.query.filter_by(username='admin').first():
            admin = User(username='admin', email='admin@votesystem.com', is_admin=True)
            admin.set_password('admin123')
            db.session.add(admin)
        if Candidate.query.count() == 0:
            samples = [
                Candidate(name='Priya Sharma', party='Progressive Alliance', bio='Former software engineer turned politician, champion of digital governance.', symbol='🌟'),
                Candidate(name='Rahul Mehta', party='National Development Party', bio='25 years of public service, focused on infrastructure and education.', symbol='🏛️'),
                Candidate(name='Ananya Iyer', party='Green Future', bio='Environmental scientist and climate policy advocate.', symbol='🌿'),
            ]
            db.session.add_all(samples)
        db.session.commit()

if __name__ == '__main__':
    create_defaults()
    app.run(debug=True)
