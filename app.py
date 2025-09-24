import os
from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from flask_jwt_extended import JWTManager, jwt_required, get_jwt_identity
from flask_cors import CORS
from dotenv import load_dotenv

# تحميل متغيرات البيئة
load_dotenv()

# استيراد التكوين والنماذج
from config import config
from models import db, User

# استيراد المسارات
from auth import auth_bp
from learning_styles import learning_bp
from personality_analyzer import personality_bp
from career_recommendations import career_bp

def create_app(config_name=None):
    """إنشاء وتكوين تطبيق Flask"""
    app = Flask(__name__)

    # تحديد بيئة التشغيل
    config_name = config_name or os.environ.get('FLASK_ENV', 'default')
    app.config.from_object(config[config_name])

    # تكوين CORS للسماح بالوصول من الواجهات الأمامية
    CORS(app, supports_credentials=True)

    # تهيئة الإضافات
    db.init_app(app)
    jwt = JWTManager(app)

    # تسجيل المسارات
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(learning_bp, url_prefix='/api/learning')
    app.register_blueprint(personality_bp, url_prefix='/api/personality')
    app.register_blueprint(career_bp, url_prefix='/api/career')

    # إنشاء الجداول عند بدء التطبيق
    with app.app_context():
        db.create_all()

    # المسارات الرئيسية
    @app.route('/')
    def index():
        """الصفحة الرئيسية"""
        return render_template('index.html')

    @app.route('/login')
    def login_page():
        """صفحة تسجيل الدخول"""
        return render_template('login.html')

    @app.route('/register')
    def register_page():
        """صفحة إنشاء حساب"""
        return render_template('register.html')

    @app.route('/dashboard')
    def dashboard():
        """لوحة تحكم المستخدم"""
        if 'user_id' not in session:
            return redirect(url_for('login_page'))
        return render_template('dashboard.html')

    @app.route('/learning-quiz')
    def learning_quiz_page():
        """صفحة اختبار أسلوب التعلم"""
        if 'user_id' not in session:
            return redirect(url_for('login_page'))
        return render_template('learning_style_quiz.html')

    @app.route('/personality-test')
    def personality_test_page():
        """صفحة اختبار الشخصية"""
        if 'user_id' not in session:
            return redirect(url_for('login_page'))
        return render_template('personality_assessment.html')

    @app.route('/interests-assessment')
    def interests_page():
        """صفحة تقييم الاهتمامات"""
        if 'user_id' not in session:
            return redirect(url_for('login_page'))
        return render_template('interests_assessment.html')

    @app.route('/career-recommendations')
    def career_recommendations_page():
        """صفحة التوصيات المهنية"""
        if 'user_id' not in session:
            return redirect(url_for('login_page'))
        return render_template('career_recommendations.html')

    @app.route('/study-tips')
    def study_tips_page():
        """صفحة نصائح الدراسة"""
        if 'user_id' not in session:
            return redirect(url_for('login_page'))
        return render_template('study_tips.html')

    @app.route('/profile')
    def profile_page():
        """صفحة الملف الشخصي"""
        if 'user_id' not in session:
            return redirect(url_for('login_page'))
        return render_template('profile.html')

    # API للحصول على معلومات التطبيق
    @app.route('/api/app-info')
    def app_info():
        """معلومات عامة عن التطبيق"""
        return jsonify({
            'app_name': 'Mueen - منصة التوجيه الأكاديمي والمهني',
            'version': '1.0.0',
            'description': 'منصة ذكية تستخدم الذكاء الاصطناعي لتحديد أساليب التعلم وتقديم التوصيات المهنية',
            'features': [
                'تقييم أساليب التعلم',
                'تحليل الشخصية',
                'تقييم الاهتمامات',
                'توصيات مهنية ذكية',
                'نصائح دراسية مخصصة'
            ]
        })

    # معالج الأخطاء
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'الصفحة غير موجودة'}), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return jsonify({'error': 'خطأ داخلي في الخادم'}), 500

    # معالج انتهاء صلاحية JWT
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({'error': 'انتهت صلاحية الجلسة، يرجى تسجيل الدخول مرة أخرى'}), 401

    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return jsonify({'error': 'رمز المصادقة غير صحيح'}), 401

    @jwt.unauthorized_loader
    def missing_token_callback(error):
        return jsonify({'error': 'مطلوب تسجيل الدخول للوصول لهذه الصفحة'}), 401

    return app

# إنشاء التطبيق
app = create_app()

if __name__ == '__main__':
    # تشغيل التطبيق في وضع التطوير
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', 'False').lower() in ['true', '1', 'yes']

    print(f"Running Mueen app on port {port}")
    print(f"Development mode: {'Enabled' if debug else 'Disabled'}")
    print("Access the application at: http://localhost:5000")

    app.run(host='0.0.0.0', port=port, debug=debug)
