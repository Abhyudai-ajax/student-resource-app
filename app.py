from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, date
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'srms-secret-key-2025'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///srms.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg', 'docx', 'txt', 'pptx'}

db = SQLAlchemy(app)

# ── MODELS ──────────────────────────────────────────────

class Resource(db.Model):
    id         = db.Column(db.Integer, primary_key=True)
    title      = db.Column(db.String(200), nullable=False)
    subject    = db.Column(db.String(100), nullable=False)
    file_type  = db.Column(db.String(20))
    filename   = db.Column(db.String(300))
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

class Assignment(db.Model):
    id          = db.Column(db.Integer, primary_key=True)
    title       = db.Column(db.String(200), nullable=False)
    subject     = db.Column(db.String(100), nullable=False)
    due_date    = db.Column(db.Date, nullable=False)
    status      = db.Column(db.String(20), default='Pending')  # Pending / Done
    notes       = db.Column(db.Text)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

class TimetableSlot(db.Model):
    id       = db.Column(db.Integer, primary_key=True)
    day      = db.Column(db.String(20), nullable=False)
    time     = db.Column(db.String(20), nullable=False)
    subject  = db.Column(db.String(100), nullable=False)
    room     = db.Column(db.String(50))
    teacher  = db.Column(db.String(100))

# ── HELPERS ─────────────────────────────────────────────

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

DAYS_ORDER = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']

# ── ROUTES ──────────────────────────────────────────────

@app.route('/')
def dashboard():
    resources_count   = Resource.query.count()
    pending_count     = Assignment.query.filter_by(status='Pending').count()
    overdue_count     = Assignment.query.filter(
        Assignment.status == 'Pending',
        Assignment.due_date < date.today()
    ).count()
    timetable_count   = TimetableSlot.query.count()
    upcoming = Assignment.query.filter(
        Assignment.status == 'Pending',
        Assignment.due_date >= date.today()
    ).order_by(Assignment.due_date).limit(4).all()
    recent_resources = Resource.query.order_by(Resource.uploaded_at.desc()).limit(4).all()
    return render_template('dashboard.html',
        resources_count=resources_count,
        pending_count=pending_count,
        overdue_count=overdue_count,
        timetable_count=timetable_count,
        upcoming=upcoming,
        recent_resources=recent_resources,
        today=date.today()
    )

# ── RESOURCES ───────────────────────────────────────────

@app.route('/resources')
def resources():
    subject_filter = request.args.get('subject', '')
    query = Resource.query
    if subject_filter:
        query = query.filter_by(subject=subject_filter)
    all_resources = query.order_by(Resource.uploaded_at.desc()).all()
    subjects = db.session.query(Resource.subject).distinct().all()
    subjects = [s[0] for s in subjects]
    return render_template('resources.html', resources=all_resources, subjects=subjects, subject_filter=subject_filter)

@app.route('/resources/add', methods=['GET', 'POST'])
def add_resource():
    if request.method == 'POST':
        title   = request.form.get('title', '').strip()
        subject = request.form.get('subject', '').strip()
        file    = request.files.get('file')
        if not title or not subject:
            flash('Title and subject are required.', 'error')
            return redirect(url_for('add_resource'))
        filename = None
        file_type = None
        if file and file.filename and allowed_file(file.filename):
            import werkzeug.utils
            safe = werkzeug.utils.secure_filename(file.filename)
            timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
            filename = f"{timestamp}_{safe}"
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            file_type = safe.rsplit('.', 1)[1].upper()
        resource = Resource(title=title, subject=subject, filename=filename, file_type=file_type)
        db.session.add(resource)
        db.session.commit()
        flash('Resource added!', 'success')
        return redirect(url_for('resources'))
    return render_template('add_resource.html')

@app.route('/resources/delete/<int:id>')
def delete_resource(id):
    r = Resource.query.get_or_404(id)
    if r.filename:
        path = os.path.join(app.config['UPLOAD_FOLDER'], r.filename)
        if os.path.exists(path):
            os.remove(path)
    db.session.delete(r)
    db.session.commit()
    flash('Resource deleted.', 'success')
    return redirect(url_for('resources'))

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# ── ASSIGNMENTS ─────────────────────────────────────────

@app.route('/assignments')
def assignments():
    status_filter = request.args.get('status', '')
    query = Assignment.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    all_assignments = query.order_by(Assignment.due_date).all()
    return render_template('assignments.html', assignments=all_assignments,
                           status_filter=status_filter, today=date.today())

@app.route('/assignments/add', methods=['GET', 'POST'])
def add_assignment():
    if request.method == 'POST':
        title    = request.form.get('title', '').strip()
        subject  = request.form.get('subject', '').strip()
        due_date = request.form.get('due_date', '')
        notes    = request.form.get('notes', '').strip()
        if not title or not subject or not due_date:
            flash('Title, subject and due date are required.', 'error')
            return redirect(url_for('add_assignment'))
        a = Assignment(
            title=title, subject=subject,
            due_date=datetime.strptime(due_date, '%Y-%m-%d').date(),
            notes=notes
        )
        db.session.add(a)
        db.session.commit()
        flash('Assignment added!', 'success')
        return redirect(url_for('assignments'))
    return render_template('add_assignment.html')

@app.route('/assignments/toggle/<int:id>')
def toggle_assignment(id):
    a = Assignment.query.get_or_404(id)
    a.status = 'Done' if a.status == 'Pending' else 'Pending'
    db.session.commit()
    return redirect(url_for('assignments'))

@app.route('/assignments/delete/<int:id>')
def delete_assignment(id):
    a = Assignment.query.get_or_404(id)
    db.session.delete(a)
    db.session.commit()
    flash('Assignment deleted.', 'success')
    return redirect(url_for('assignments'))

# ── TIMETABLE ───────────────────────────────────────────

@app.route('/timetable')
def timetable():
    slots = TimetableSlot.query.all()
    grid = {day: {} for day in DAYS_ORDER}
    times = sorted(set(s.time for s in slots))
    for s in slots:
        grid[s.day][s.time] = s
    return render_template('timetable.html', grid=grid, days=DAYS_ORDER, times=times, slots=slots)

@app.route('/timetable/add', methods=['GET', 'POST'])
def add_slot():
    if request.method == 'POST':
        day     = request.form.get('day', '')
        time    = request.form.get('time', '').strip()
        subject = request.form.get('subject', '').strip()
        room    = request.form.get('room', '').strip()
        teacher = request.form.get('teacher', '').strip()
        if not day or not time or not subject:
            flash('Day, time and subject are required.', 'error')
            return redirect(url_for('add_slot'))
        slot = TimetableSlot(day=day, time=time, subject=subject, room=room, teacher=teacher)
        db.session.add(slot)
        db.session.commit()
        flash('Slot added!', 'success')
        return redirect(url_for('timetable'))
    return render_template('add_slot.html', days=DAYS_ORDER)

@app.route('/timetable/delete/<int:id>')
def delete_slot(id):
    s = TimetableSlot.query.get_or_404(id)
    db.session.delete(s)
    db.session.commit()
    return redirect(url_for('timetable'))

# ── INIT ────────────────────────────────────────────────

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
