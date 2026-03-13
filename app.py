import os
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from database import db, Candidate
from utils.resume_parser import extract_resume_data
from utils.face_utils import get_face_encoding, compare_faces

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key' # Change this in production
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///candidates.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# File upload settings
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_PHOTO_EXTENSIONS = {'png', 'jpg', 'jpeg'}
ALLOWED_RESUME_EXTENSIONS = {'pdf'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Initialize Database
db.init_app(app)

with app.app_context():
    db.create_all()

def allowed_file(filename, allowed_extensions):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions

@app.route('/')
def index():
    return render_template('base.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        linkedin = request.form.get('linkedin')
        github = request.form.get('github')
        
        photo = request.files.get('photo')
        resume = request.files.get('resume')
        
        if not name or not email or not photo or not resume:
            flash('All required fields must be filled.', 'danger')
            return redirect(request.url)
            
        if not allowed_file(photo.filename, ALLOWED_PHOTO_EXTENSIONS):
            flash('Invalid photo format. Allowed: jpg, png', 'danger')
            return redirect(request.url)
            
        if not allowed_file(resume.filename, ALLOWED_RESUME_EXTENSIONS):
            flash('Invalid resume format. Allowed: pdf', 'danger')
            return redirect(request.url)

        # Ensure user with email doesn't exist
        existing_candidate = Candidate.query.filter_by(email=email).first()
        if existing_candidate:
            flash('Candidate with this email already exists.', 'danger')
            return redirect(request.url)

        # Secure file paths
        photo_filename = f"{email.split('@')[0]}_{photo.filename}"
        resume_filename = f"{email.split('@')[0]}_{resume.filename}"
        
        # Create directories if they don't exist
        os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'photos'), exist_ok=True)
        os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'resumes'), exist_ok=True)
        
        photo_path = os.path.join(app.config['UPLOAD_FOLDER'], 'photos', photo_filename)
        resume_path = os.path.join(app.config['UPLOAD_FOLDER'], 'resumes', resume_filename)
        
        try:
            photo.save(photo_path)
            resume.save(resume_path)
        except Exception as e:
            flash(f'Error saving files: {str(e)}', 'danger')
            return redirect(request.url)
        
        # 1. Face Encoding
        face_encoding = get_face_encoding(photo_path)
        if not face_encoding:
            flash('Could not detect a clear face in the uploaded photo. Please try another.', 'danger')
            try:
                os.remove(photo_path) # Cleanup
                os.remove(resume_path)
            except:
                pass
            return redirect(request.url)
            
        # 2. Resume Parsing
        try:
            resume_data = extract_resume_data(resume_path)
        except Exception as e:
            print(f"Error parsing resume: {e}")
            resume_data = {}
        
        # Merge parsed links if user left them blank
        final_linked = linkedin if linkedin else resume_data.get('linkedin')
        final_github = github if github else resume_data.get('github')
        
        # 3. DB Save - normalize paths to forward slashes for cross-platform compatibility
        normalized_photo_path = photo_path.replace('\\', '/')
        normalized_resume_path = resume_path.replace('\\', '/')
        
        try:
            new_candidate = Candidate(
                name=name,
                email=email,
                linkedin=final_linked,
                github=final_github,
                photo_path=normalized_photo_path,
                resume_path=normalized_resume_path,
                face_encoding=face_encoding,
                skills=resume_data.get('skills', ''),
                education=resume_data.get('education', ''),
                projects=resume_data.get('projects', ''),
                resume_embedding=resume_data.get('resume_embedding', None)
            )
            db.session.add(new_candidate)
            db.session.commit()
            
            flash('Registration Successful! Your face has been encoded and resume parsed.', 'success')
            return redirect(url_for('index'))
        except Exception as e:
            db.session.rollback()
            print(f"Error saving to database: {e}")
            flash(f'Error saving candidate: {str(e)}', 'danger')
            return redirect(request.url)
        
    return render_template('register.html')

@app.route('/verify')
def verify():
    return render_template('verify.html')

@app.route('/api/verify', methods=['POST'])
def verify_api():
    try:
        data = request.json
        image_data = data.get('image')
        
        if not image_data:
            return jsonify({'success': False, 'message': 'No image provided'}), 400
            
        # Remove header of base64 string
        import base64
        import numpy as np
        import cv2

        try:
            encoded_data = image_data.split(',')[1]
            nparr = np.frombuffer(base64.b64decode(encoded_data), np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if img is None:
                return jsonify({'success': False, 'message': 'Invalid image data provided'}), 400
            
            # Convert BGR (OpenCV) to RGB (face_recognition)
            rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        except Exception as image_err:
            print(f"Error processing image: {image_err}")
            return jsonify({'success': False, 'message': 'Error processing image data'}), 400
        
        candidate_id = data.get('candidate_id')
        if not candidate_id:
            return jsonify({'success': False, 'message': 'No candidate ID provided'}), 400

        candidate = Candidate.query.filter_by(email=candidate_id).first()
        if not candidate:
            return jsonify({'success': False, 'message': 'Candidate not found.'}), 404

        if not candidate.face_encoding:
            return jsonify({'success': False, 'message': 'Candidate has no registered face.'}), 400

        is_match, distance = compare_faces(candidate.face_encoding, rgb_img)
        
        if is_match:
            candidate.is_authenticated = True
            candidate.distance_score = float(distance) if distance is not None else None
            import datetime
            candidate.verified_time = datetime.datetime.utcnow()
            db.session.commit()
            
            return jsonify({
                'success': True, 
                'name': candidate.name,
                'distance': distance,
                'redirect': url_for('dashboard')
            })
            
        return jsonify({'success': False, 'message': 'Face identity not matched with candidate.', 'distance': distance})
        
    except Exception as e:
        print(f"Error during verification: {e}")
        return jsonify({'success': False, 'message': 'Internal server error during verification.'}), 500

@app.route('/dashboard')
def dashboard():
    candidates = Candidate.query.filter_by(is_authenticated=True).order_by(Candidate.created_at.desc()).all()
    return render_template('hr_dashboard.html', candidates=candidates)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
