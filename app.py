from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
from datetime import datetime
import uuid

app = Flask(__name__)
app.config['SECRET_KEY'] = 'studyreels2024secretkey'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max
app.config['ALLOWED_EXTENSIONS'] = {'mp4', 'webm', 'ogg'}

db = SQLAlchemy(app)

# Database Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    profile_pic = db.Column(db.String(200), default='default.png')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Video(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    video_file = db.Column(db.String(200), nullable=False)
    views = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship('User', backref='videos')

class Like(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    video_id = db.Column(db.Integer, db.ForeignKey('video.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Save(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    video_id = db.Column(db.Integer, db.ForeignKey('video.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def get_video_count(user_id):
    return Video.query.filter_by(user_id=user_id).count()

def get_likes_count(video_id):
    return Like.query.filter_by(video_id=video_id).count()

def get_saves_count(video_id):
    return Save.query.filter_by(video_id=video_id).count()

def is_liked(user_id, video_id):
    return Like.query.filter_by(user_id=user_id, video_id=video_id).first() is not None

def is_saved(user_id, video_id):
    return Save.query.filter_by(user_id=user_id, video_id=video_id).first() is not None

# Routes
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('feed'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        if User.query.filter_by(username=username).first():
            return render_template('register.html', error='Username already exists')
        if User.query.filter_by(email=email).first():
            return render_template('register.html', error='Email already exists')
        
        hashed_pw = generate_password_hash(password)
        new_user = User(username=username, email=email, password=hashed_pw)
        db.session.add(new_user)
        db.session.commit()
        
        session['user_id'] = new_user.id
        session['username'] = new_user.username
        return redirect(url_for('feed'))
    
    return render_template('register.html')

@app.route('/login', methods=['POST'])
def login():
    username = request.form['username']
    password = request.form['password']
    
    user = User.query.filter_by(username=username).first()
    
    if user and check_password_hash(user.password, password):
        session['user_id'] = user.id
        session['username'] = user.username
        return redirect(url_for('feed'))
    
    return render_template('index.html', error='Invalid username or password')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('username', None)
    return redirect(url_for('index'))

@app.route('/feed', methods=['GET', 'POST'])
def feed():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    videos = Video.query.order_by(Video.created_at.desc()).all()
    video_data = []
    
    for video in videos:
        video_data.append({
            'video': video,
            'user': video.user,
            'likes': get_likes_count(video.id),
            'saves': get_saves_count(video.id),
            'is_liked': is_liked(session['user_id'], video.id),
            'is_saved': is_saved(session['user_id'], video.id)
        })
    
    return render_template('feed.html', videos=video_data, username=session['username'])

@app.route('/upload', methods=['GET', 'POST'])
def upload():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        video = request.files['video']
        
        if video and allowed_file(video.filename):
            filename = str(uuid.uuid4()) + '.' + video.filename.rsplit('.', 1)[1].lower()
            video.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            
            new_video = Video(
                user_id=session['user_id'],
                title=title,
                description=description,
                video_file=filename
            )
            db.session.add(new_video)
            db.session.commit()
            
            return redirect(url_for('feed'))
    
    return render_template('upload.html', username=session['username'])

@app.route('/video/<int:video_id>')
def video_view(video_id):
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    video = Video.query.get_or_404(video_id)
    video.views += 1
    db.session.commit()
    
    video_data = {
        'video': video,
        'user': video.user,
        'likes': get_likes_count(video.id),
        'saves': get_saves_count(video.id),
        'is_liked': is_liked(session['user_id'], video.id),
        'is_saved': is_saved(session['user_id'], video.id)
    }
    
    return render_template('video.html', video_data=video_data, username=session['username'])

@app.route('/like/<int:video_id>', methods=['POST'])
def like(video_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    existing_like = Like.query.filter_by(user_id=session['user_id'], video_id=video_id).first()
    
    if existing_like:
        db.session.delete(existing_like)
        db.session.commit()
        liked = False
    else:
        new_like = Like(user_id=session['user_id'], video_id=video_id)
        db.session.add(new_like)
        db.session.commit()
        liked = True
    
    likes_count = get_likes_count(video_id)
    return jsonify({'liked': liked, 'likes': likes_count})

@app.route('/save/<int:video_id>', methods=['POST'])
def save(video_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    existing_save = Save.query.filter_by(user_id=session['user_id'], video_id=video_id).first()
    
    if existing_save:
        db.session.delete(existing_save)
        db.session.commit()
        saved = False
    else:
        new_save = Save(user_id=session['user_id'], video_id=video_id)
        db.session.add(new_save)
        db.session.commit()
        saved = True
    
    saves_count = get_saves_count(video_id)
    return jsonify({'saved': saved, 'saves': saves_count})

@app.route('/profile/<username>')
def profile(username):
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    user = User.query.filter_by(username=username).first_or_404()
    videos = Video.query.filter_by(user_id=user.id).order_by(Video.created_at.desc()).all()
    
    video_data = []
    for video in videos:
        video_data.append({
            'video': video,
            'likes': get_likes_count(video.id),
            'saves': get_saves_count(video.id),
            'is_liked': is_liked(session['user_id'], video.id),
            'is_saved': is_saved(session['user_id'], video.id)
        })
    
    total_likes = sum(get_likes_count(v.id) for v in videos)
    
    return render_template('profile.html', profile_user=user, videos=video_data, 
                         total_likes=total_likes, username=session['username'])

@app.route('/my-likes')
def my_likes():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    likes = Like.query.filter_by(user_id=session['user_id']).all()
    video_data = []
    
    for like in likes:
        video = Video.query.get(like.video_id)
        if video:
            video_data.append({
                'video': video,
                'user': video.user,
                'likes': get_likes_count(video.id),
                'saves': get_saves_count(video.id),
                'is_liked': True,
                'is_saved': is_saved(session['user_id'], video.id)
            })
    
    return render_template('my_likes.html', videos=video_data, username=session['username'])

@app.route('/my-saves')
def my_saves():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    saves = Save.query.filter_by(user_id=session['user_id']).all()
    video_data = []
    
    for save in saves:
        video = Video.query.get(save.video_id)
        if video:
            video_data.append({
                'video': video,
                'user': video.user,
                'likes': get_likes_count(video.id),
                'saves': get_saves_count(video.id),
                'is_liked': is_liked(session['user_id'], video.id),
                'is_saved': True
            })
    
    return render_template('my_saves.html', videos=video_data, username=session['username'])

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/static/images/<filename>')
def default_pic(filename):
    return send_from_directory('static/images', filename)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=8000)

