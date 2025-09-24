from flask import Blueprint, request, jsonify, session
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from models import db, User
from datetime import timedelta

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    try:
        data = request.get_json()

        # التحقق من البيانات المطلوبة
        required_fields = ['username', 'email', 'password', 'full_name']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'حقل {field} مطلوب'}), 400

        username = data.get('username').strip()
        email = data.get('email').strip()
        password = data.get('password')
        full_name = data.get('full_name').strip()

        # التحقق من طول كلمة المرور
        if len(password) < 6:
            return jsonify({'error': 'كلمة المرور يجب أن تكون 6 أحرف على الأقل'}), 400

        # التحقق من عدم وجود المستخدم مسبقاً
        if User.query.filter_by(username=username).first():
            return jsonify({'error': 'اسم المستخدم موجود مسبقاً'}), 400

        if User.query.filter_by(email=email).first():
            return jsonify({'error': 'البريد الإلكتروني مسجل مسبقاً'}), 400

        # إنشاء مستخدم جديد
        new_user = User(
            username=username,
            email=email,
            full_name=full_name
        )
        new_user.set_password(password)

        db.session.add(new_user)
        db.session.commit()

        # إنشاء token
        access_token = create_access_token(
            identity=username,
            expires_delta=timedelta(days=1)
        )

        return jsonify({
            'message': 'تم إنشاء الحساب بنجاح',
            'access_token': access_token,
            'user': new_user.to_dict()
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'حدث خطأ: {str(e)}'}), 500

@auth_bp.route('/login', methods=['POST'])
def login():
    try:
        data = request.get_json()

        if not data.get('username') or not data.get('password'):
            return jsonify({'error': 'اسم المستخدم وكلمة المرور مطلوبان'}), 400

        username = data.get('username').strip()
        password = data.get('password')

        # البحث عن المستخدم
        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            # إنشاء token
            access_token = create_access_token(
                identity=username,
                expires_delta=timedelta(days=1)
            )

            # حفظ معرف المستخدم في الجلسة
            session['user_id'] = user.id
            session['username'] = user.username

            return jsonify({
                'message': 'تم تسجيل الدخول بنجاح',
                'access_token': access_token,
                'user': user.to_dict()
            }), 200
        else:
            return jsonify({'error': 'اسم المستخدم أو كلمة المرور غير صحيحة'}), 401

    except Exception as e:
        return jsonify({'error': f'حدث خطأ: {str(e)}'}), 500

@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    try:
        # مسح الجلسة
        session.pop('user_id', None)
        session.pop('username', None)

        return jsonify({'message': 'تم تسجيل الخروج بنجاح'}), 200

    except Exception as e:
        return jsonify({'error': f'حدث خطأ: {str(e)}'}), 500

@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    try:
        current_user = get_jwt_identity()
        user = User.query.filter_by(username=current_user).first()

        if not user:
            return jsonify({'error': 'المستخدم غير موجود'}), 404

        # جمع بيانات التقييمات
        profile_data = user.to_dict()

        if user.learning_style:
            profile_data['learning_style'] = user.learning_style.to_dict()

        if user.personality:
            profile_data['personality'] = user.personality.to_dict()

        if user.interests:
            profile_data['interests'] = user.interests.to_dict()

        # آخر التوصيات
        if user.recommendations:
            latest_recommendation = user.recommendations[-1]
            profile_data['latest_recommendation'] = latest_recommendation.to_dict()

        return jsonify(profile_data), 200

    except Exception as e:
        return jsonify({'error': f'حدث خطأ: {str(e)}'}), 500

@auth_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    try:
        current_user = get_jwt_identity()
        user = User.query.filter_by(username=current_user).first()

        if not user:
            return jsonify({'error': 'المستخدم غير موجود'}), 404

        data = request.get_json()

        # تحديث البيانات المسموحة
        if data.get('full_name'):
            user.full_name = data.get('full_name').strip()

        if data.get('email'):
            # التحقق من عدم وجود البريد الإلكتروني مع مستخدم آخر
            existing_user = User.query.filter(
                User.email == data.get('email').strip(),
                User.id != user.id
            ).first()

            if existing_user:
                return jsonify({'error': 'البريد الإلكتروني مستخدم من قبل مستخدم آخر'}), 400

            user.email = data.get('email').strip()

        # تغيير كلمة المرور
        if data.get('new_password'):
            if not data.get('current_password'):
                return jsonify({'error': 'كلمة المرور الحالية مطلوبة'}), 400

            if not user.check_password(data.get('current_password')):
                return jsonify({'error': 'كلمة المرور الحالية غير صحيحة'}), 400

            if len(data.get('new_password')) < 6:
                return jsonify({'error': 'كلمة المرور الجديدة يجب أن تكون 6 أحرف على الأقل'}), 400

            user.set_password(data.get('new_password'))

        db.session.commit()

        return jsonify({
            'message': 'تم تحديث الملف الشخصي بنجاح',
            'user': user.to_dict()
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'حدث خطأ: {str(e)}'}), 500

@auth_bp.route('/delete-account', methods=['DELETE'])
@jwt_required()
def delete_account():
    try:
        current_user = get_jwt_identity()
        user = User.query.filter_by(username=current_user).first()

        if not user:
            return jsonify({'error': 'المستخدم غير موجود'}), 404

        data = request.get_json()

        # التحقق من كلمة المرور للتأكيد
        if not data.get('password'):
            return jsonify({'error': 'كلمة المرور مطلوبة لحذف الحساب'}), 400

        if not user.check_password(data.get('password')):
            return jsonify({'error': 'كلمة المرور غير صحيحة'}), 400

        # حذف الحساب (سيحذف كل البيانات المرتبطة بسبب cascade)
        db.session.delete(user)
        db.session.commit()

        # مسح الجلسة
        session.pop('user_id', None)
        session.pop('username', None)

        return jsonify({'message': 'تم حذف الحساب بنجاح'}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'حدث خطأ: {str(e)}'}), 500

def get_current_user():
    """دالة مساعدة للحصول على المستخدم الحالي"""
    try:
        current_username = get_jwt_identity()
        if current_username:
            return User.query.filter_by(username=current_username).first()
        return None
    except:
        return None
