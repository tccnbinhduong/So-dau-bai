from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import calendar
from functools import wraps

app = Flask(__name__)
app.secret_key = 'supersecretkey123'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Models
class Teacher(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ma_gv = db.Column(db.String(20), unique=True, nullable=False)  # mã giáo viên để đăng nhập
    ho_ten = db.Column(db.String(100), nullable=False)
    sdt = db.Column(db.String(15))
    mon_day = db.Column(db.String(50))

class SoDauBai(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey('teacher.id'), nullable=False)
    mon_hoc = db.Column(db.String(50), nullable=False)
    ngay_day = db.Column(db.Date, nullable=False)
    lop_day = db.Column(db.String(20), nullable=False)
    so_tiet = db.Column(db.Integer, nullable=False)
    tiet_bat_dau = db.Column(db.Integer)
    si_so = db.Column(db.Integer)
    hs_vang = db.Column(db.Text)  # danh sách học sinh vắng, cách nhau bởi dấu phẩy
    noi_dung = db.Column(db.Text)
    nhan_xet = db.Column(db.Text)

# Tạo CSDL lần đầu
@app.before_first_request
def create_tables():
    db.create_all()
    # Tạo admin mặc định nếu chưa có
    if not Teacher.query.filter_by(ma_gv='admin').first():
        admin = Teacher(ma_gv='admin', ho_ten='Quản trị viên', mon_day='Admin')
        db.session.add(admin)
        db.session.commit()

# Decorator kiểm tra đăng nhập giáo viên
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'teacher_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

# Decorator admin
def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'admin' not in session:
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated

# ====================== GIÁO VIÊN ======================
@app.route('/')
def login():
    return render_template('login.html')

@app.route('/login', methods=['POST'])
def do_login():
    ma_gv = request.form['ma_gv']
    teacher = Teacher.query.filter_by(ma_gv=ma_gv).first()
    if teacher and teacher.mon_day != 'Admin':
        session['teacher_id'] = teacher.id
        session['ho_ten'] = teacher.ho_ten
        return redirect(url_for('teacher_dashboard'))
    else:
        flash('Mã giáo viên sai hoặc không tồn tại!')
        return redirect(url_for('login'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/teacher')
@login_required
def teacher_dashboard():
    records = SoDauBai.query.filter_by(teacher_id=session['teacher_id']).order_by(SoDauBai.ngay_day.desc()).all()
    return render_template('teacher_dashboard.html', records=records)

@app.route('/add', methods=['GET', 'POST'])
@login_required
def add_record():
    if request.method == 'POST':
        record = SoDauBai(
            teacher_id=session['teacher_id'],
            mon_hoc=request.form['mon_hoc'],
            ngay_day=datetime.strptime(request.form['ngay_day'], '%Y-%m-%d'),
            lop_day=request.form['lop_day'],
            so_tiet=int(request.form['so_tiet']),
            tiet_bat_dau=request.form.get('tiet_bat_dau'),
            si_so=request.form.get('si_so'),
            hs_vang=request.form.get('hs_vang'),
            noi_dung=request.form['noi_dung'],
            nhan_xet=request.form.get('nhan_xet')
        )
        db.session.add(record)
        db.session.commit()
        flash('Thêm sổ đầu bài thành công!')
        return redirect(url_for('teacher_dashboard'))
    return render_template('add_record.html')

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_record(id):
    record = SoDauBai.query.get_or_404(id)
    if record.teacher_id != session['teacher_id']:
        flash('Bạn không có quyền sửa bản ghi này!')
        return redirect(url_for('teacher_dashboard'))
    
    if request.method == 'POST':
        record.mon_hoc = request.form['mon_hoc']
        record.ngay_day = datetime.strptime(request.form['ngay_day'], '%Y-%m-%d')
        record.lop_day = request.form['lop_day']
        record.so_tiet = int(request.form['so_tiet'])
        record.tiet_bat_dau = request.form.get('tiet_bat_dau')
        record.si_so = request.form.get('si_so')
        record.hs_vang = request.form.get('hs_vang')
        record.noi_dung = request.form['noi_dung']
        record.nhan_xet = request.form.get('nhan_xet')
        db.session.commit()
        flash('Sửa thành công!')
        return redirect(url_for('teacher_dashboard'))
    return render_template('edit_record.html', record=record)

@app.route('/delete/<int:id>')
@login_required
def delete_record(id):
    record = SoDauBai.query.get_or_404(id)
    if record.teacher_id == session['teacher_id']:
        db.session.delete(record)
        db.session.commit()
        flash('Đã xóa!')
    return redirect(url_for('teacher_dashboard'))

@app.route('/stats')
@login_required
def stats_teacher():
    teacher_id = session['teacher_id']
    # Thống kê theo tuần hiện tại
    today = datetime.today()
    start_week = today - timedelta(days=today.weekday())
    end_week = start_week + timedelta(days=6)
    
    week_records = SoDauBai.query.filter(
        SoDauBai.teacher_id == teacher_id,
        SoDauBai.ngay_day.between(start_week.date(), end_week.date())
    ).all()
    
    month_records = SoDauBai.query.filter(
        db.extract('month', SoDauBai.ngay_day) == today.month,
        db.extract('year', SoDauBai.ngay_day) == today.year,
        SoDauBai.teacher_id == teacher_id
    ).all()
    
    # Tổng hợp
    stats_week = {}
    stats_month = {}
    for r in week_records:
        key = f"{r.mon_hoc} - {r.lop_day}"
        stats_week[key] = stats_week.get(key, 0) + r.so_tiet
    for r in month_records:
        key = f"{r.mon_hoc} - {r.lop_day}"
        stats_month[key] = stats_month.get(key, 0) + r.so_tiet
    
    return render_template('stats_teacher.html', stats_week=stats_week, stats_month=stats_month)

# ====================== QUẢN TRỊ VIÊN ======================
@app.route('/admin_login')
def admin_login():
    return render_template('admin_login.html')

@app.route('/admin_login', methods=['POST'])
def do_admin_login():
    if request.form['password'] == 'tccnbd':
        session['admin'] = True
        return redirect(url_for('admin_dashboard'))
    else:
        flash('Mật khẩu sai!')
        return redirect(url_for('admin_login'))

@app.route('/admin_logout')
def admin_logout():
    session.pop('admin', None)
    return redirect(url_for('admin_login'))

@app.route('/admin')
@admin_required
def admin_dashboard():
    return render_template('admin_dashboard.html')

@app.route('/admin/teachers', methods=['GET', 'POST'])
@admin_required
def admin_teachers():
    if request.method == 'POST':
        if 'delete' in request.form:
            teacher = Teacher.query.get(request.form['delete'])
            if teacher and teacher.ma_gv != 'admin':
                db.session.delete(teacher)
                db.session.commit()
        else:
            ma_gv = request.form['ma_gv']
            if Teacher.query.filter_by(ma_gv=ma_gv).first():
                flash('Mã giáo viên đã tồn tại!')
            else:
                teacher = Teacher(
                    ma_gv=ma_gv,
                    ho_ten=request.form['ho_ten'],
                    sdt=request.form['sdt'],
                    mon_day=request.form['mon_day']
                )
                db.session.add(teacher)
                db.session.commit()
                flash('Thêm giáo viên thành công!')
    teachers = Teacher.query.all()
    return render_template('admin_teachers.html', teachers=teachers)

@app.route('/admin/records')
@admin_required
def admin_records():
    records = SoDauBai.query.order_by(SoDauBai.ngay_day.desc()).all()
    return render_template('admin_records.html', records=records)

@app.route('/admin/report')
@admin_required
def admin_report():
    teachers = Teacher.query.all()
    report = []
    for t in teachers:
        if t.mon_day == 'Admin': continue
        all_records = SoDauBai.query.filter_by(teacher_id=t.id).all()
        total_tiet = sum(r.so_tiet for r in all_records)
        report.append({
            'teacher': t,
            'total': total_tiet
        })
    return render_template('admin_report.html', report=report)

if __name__ == '__main__':
    app.run(debug=True)
