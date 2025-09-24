import json
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, User, LearningStyle, QuizResponse, UserLearningProgress
from datetime import datetime
import os

# تحقق من وجود Google Generative AI وتحميلها
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    print("تحذير: مكتبة google-generativeai غير مثبتة. سيتم استخدام التحليل الأساسي.")

learning_bp = Blueprint('learning', __name__)

class LearningStyleAssessor:
    def __init__(self):
        self.gemini_model = None
        if GEMINI_AVAILABLE:
            api_key = os.environ.get('GEMINI_API_KEY')
            if api_key:
                try:
                    genai.configure(api_key=api_key)
                    self.gemini_model = genai.GenerativeModel('gemini-pro')
                except Exception as e:
                    print(f"خطأ في إعداد Gemini API: {e}")

        self.style_weights = {
            'visual': [
                'صور', 'رسوم', 'مخططات', 'ألوان', 'فيديو', 'خرائط', 'أشكال', 'بصري',
                'pictures', 'diagrams', 'charts', 'colors', 'video', 'maps', 'visual', 'graphics'
            ],
            'auditory': [
                'استماع', 'صوت', 'موسيقى', 'مناقشة', 'شرح', 'محاضرة', 'سمعي', 'تسجيل',
                'listening', 'sound', 'music', 'discussion', 'explaining', 'lecture', 'audio'
            ],
            'reading_writing': [
                'قراءة', 'كتابة', 'نصوص', 'ملاحظات', 'كتب', 'مقالات', 'تدوين', 'قوائم',
                'reading', 'writing', 'text', 'notes', 'books', 'articles', 'lists'
            ],
            'kinesthetic': [
                'عملي', 'تجارب', 'حركة', 'نشاط', 'ممارسة', 'لمس', 'تطبيق', 'حسي',
                'hands-on', 'experiments', 'movement', 'activity', 'practice', 'touch', 'kinesthetic'
            ],
            'logical': [
                'منطق', 'تحليل', 'أنماط', 'نظم', 'استنتاج', 'رياضيات', 'حل مشاكل', 'تسلسل',
                'logic', 'analysis', 'patterns', 'systems', 'reasoning', 'math', 'problem-solving'
            ],
            'social': [
                'مجموعات', 'تعاون', 'فريق', 'مشاركة', 'اجتماعي', 'نقاش', 'آخرين',
                'groups', 'collaboration', 'team', 'sharing', 'social', 'discussion', 'others'
            ],
            'solitary': [
                'وحيد', 'فردي', 'هدوء', 'استقلال', 'تأمل', 'تركيز', 'منعزل', 'ذاتي',
                'alone', 'individual', 'quiet', 'independent', 'self-study', 'solitary', 'reflection'
            ]
        }
        self.learning_resources = self._load_learning_resources()

    def _load_learning_resources(self):
        """تحميل موارد التعلم من ملف JSON"""
        try:
            with open('data/learning_resources.json', 'r', encoding='utf-8') as f:
                return json.load(f).get('learning_resources', [])
        except FileNotFoundError:
            print("Warning: learning_resources.json not found.")
            return []
        except Exception as e:
            print(f"Error loading learning_resources.json: {e}")
            return []

    def assess_learning_style(self, quiz_responses):
        """تحليل إجابات الاختبار وحساب درجات أساليب التعلم"""
        scores = {style: 0 for style in self.style_weights.keys()}

        for question_id, selected_value in quiz_responses.items():
            # Assuming selected_value directly corresponds to a learning style or a keyword
            # For multiple choice, selected_value is like 'visual', 'auditory', etc.
            # For likert, selected_value is '1', '2', '3', '4', '5'

            # If it's a multiple choice, the value itself is the style
            if selected_value in scores:
                scores[selected_value] += 1 # Give a point for the selected style
            
            # Additionally, check for keywords in the selected_value if it's a text response
            # This part might be more relevant for open-ended questions, but for now,
            # we'll assume direct mapping for multiple choice.
            # If the quiz_questions.json has options with 'value' that are learning styles,
            # then the above 'if selected_value in scores' is sufficient.
            # If the options are more generic, we might need to map them.
            
            # For now, let's assume the 'value' in quiz_questions.json directly maps to a style.
            # If not, we would need to load quiz_questions.json here to get the full option text
            # and then check keywords. For simplicity, we'll stick to direct mapping for now.
            # The current quiz_questions.json has values like "visual", "auditory", etc.
            # So, direct mapping is appropriate.

        # تطبيع الدرجات لتكون بين 0-100
        total_score = sum(abs(score) for score in scores.values())
        if total_score > 0:
            normalized_scores = {}
            for style, score in scores.items():
                # تحويل النتائج السلبية إلى إيجابية وتطبيعها
                positive_score = max(0, score + abs(min(scores.values())))
                normalized_scores[style] = round((positive_score / total_score) * 100, 2)
        else:
            # إذا لم يكن هناك تطابق، أعط درجات متساوية
            normalized_scores = {style: 14.3 for style in self.style_weights.keys()}

        # تحديد النمط المهيمن
        dominant_style = max(normalized_scores, key=normalized_scores.get)

        return normalized_scores, dominant_style

    def generate_study_tips(self, dominant_style):
        """إنتاج نصائح دراسية مخصصة بناءً على نمط التعلم"""
        tips_database = {
            'visual': [
                "استخدم الخرائط الذهنية والرسوم البيانية لتنظيم المعلومات",
                "اعتمد على الألوان المختلفة لتمييز المفاهيم المهمة",
                "شاهد مقاطع فيديو تعليمية ومحاضرات مصورة",
                "ارسم مخططات وجداول توضيحية للمفاهيم المعقدة",
                "استخدم البطاقات التعليمية الملونة والصور التوضيحية"
            ],
            'auditory': [
                "اقرأ المعلومات بصوت عالٍ أثناء الدراسة",
                "ناقش المواضيع مع زملائك أو اشرحها لشخص آخر",
                "استمع للتسجيلات الصوتية والمحاضرات المسموعة",
                "استخدم الموسيقى والإيقاع لحفظ المعلومات المهمة",
                "اشترك في مجموعات نقاش أو جلسات دراسة جماعية"
            ],
            'reading_writing': [
                "اكتب ملاحظات مفصلة ولخص المعلومات بكلماتك الخاصة",
                "اقرأ مصادر متعددة ومتنوعة حول نفس الموضوع",
                "استخدم القوائم والجداول المنظمة لترتيب المعلومات",
                "اكتب مقالات ونصوص تطبيقية حول ما تتعلمه",
                "حل الاختبارات الكتابية والتمارين النصية بانتظام"
            ],
            'kinesthetic': [
                "طبق المعلومات النظرية عملياً من خلال التجارب والأنشطة",
                "استخدم النماذج والأدوات الملموسة للتعلم",
                "اربط عملية التعلم بالحركة والنشاط البدني",
                "جرب المحاكاة والتطبيقات العملية للمفاهيم",
                "خذ فترات راحة منتظمة وتحرك أثناء الدراسة"
            ],
            'logical': [
                "نظم المعلومات في تسلسل منطقي ومتدرج",
                "استخدم الأنماط والقوانين والقواعد لفهم المعلومات",
                "حل المسائل الرياضية والألغاز المنطقية",
                "اربط المفاهيم الجديدة بالمعرفة السابقة بطريقة منطقية",
                "استخدم التحليل والاستنتاج في دراسة المواضيع المعقدة"
            ],
            'social': [
                "شارك في مجموعات الدراسة والأنشطة التعاونية",
                "اطلب المساعدة من المعلمين والزملاء عند الحاجة",
                "شارك في المناقشات الجماعية والعصف الذهني",
                "علم الآخرين ما تعلمته لتعزيز فهمك",
                "اشترك في الأنشطة الاجتماعية التعليمية"
            ],
            'solitary': [
                "ادرس في مكان هادئ ومنعزل عن المشتتات",
                "ضع جدولاً زمنياً شخصياً للدراسة الذاتية",
                "استخدم تقنيات التأمل والتركيز العميق",
                "اعتمد على الكتب والمصادر الشخصية للتعلم",
                "خصص وقتاً للتفكير والتأمل في ما تعلمته"
            ]
        }
        return tips_database.get(dominant_style, [])

    def generate_learning_plan(self, dominant_style):
        """إنشاء خطة تعلمية مقترحة بناءً على نمط التعلم"""
        plan_templates = {
            'visual': [
                "المرحلة 1: فهم المفاهيم بالرسوم البيانية والمخططات.",
                "المرحلة 2: تطبيق التعلم من خلال إنشاء عروض تقديمية مرئية.",
                "المرحلة 3: مراجعة المواد باستخدام الخرائط الذهنية الملونة."
            ],
            'auditory': [
                "المرحلة 1: الاستماع للمحاضرات الصوتية والمناقشات.",
                "المرحلة 2: شرح المفاهيم بصوت عالٍ أو لزميل.",
                "المرحلة 3: مراجعة المواد من خلال التسجيلات الصوتية."
            ],
            'reading_writing': [
                "المرحلة 1: قراءة الكتب والمقالات المتخصصة وتدوين الملاحظات.",
                "المرحلة 2: تلخيص المعلومات وإعادة صياغتها كتابيًا.",
                "المرحلة 3: كتابة مقالات أو تقارير حول المواضيع المدروسة."
            ],
            'kinesthetic': [
                "المرحلة 1: البدء بالتجارب العملية والتطبيق المباشر.",
                "المرحلة 2: المشاركة في الأنشطة التفاعلية والمحاكاة.",
                "المرحلة 3: مراجعة المواد من خلال حل المشكلات عمليًا."
            ],
            'logical': [
                "المرحلة 1: تحليل المفاهيم وتحديد العلاقات المنطقية.",
                "المرحلة 2: حل المسائل والألغاز التي تتطلب التفكير النقدي.",
                "المرحلة 3: بناء نماذج أو أنظمة لفهم كيفية عمل الأشياء."
            ],
            'social': [
                "المرحلة 1: الانضمام إلى مجموعات دراسية والمشاركة في المناقشات.",
                "المرحلة 2: التعلم من خلال التدريس للآخرين والتعاون في المشاريع.",
                "المرحلة 3: الحصول على تغذية راجعة من الزملاء والمعلمين."
            ],
            'solitary': [
                "المرحلة 1: الدراسة في بيئة هادئة ومنعزلة لزيادة التركيز.",
                "المرحلة 2: التفكير العميق والتأمل في المفاهيم الجديدة.",
                "المرحلة 3: تقييم الذات وتحديد الفجوات المعرفية بشكل مستقل."
            ]
        }
        return plan_templates.get(dominant_style, [])

    def get_course_suggestions(self, dominant_style, limit=3):
        """الحصول على اقتراحات دورات تدريبية بناءً على نمط التعلم"""
        suggestions = [
            resource for resource in self.learning_resources
            if dominant_style in resource.get('learning_styles', [])
        ]
        return suggestions[:limit]

# إنشاء مثيل من المقيم
assessor = LearningStyleAssessor()

@learning_bp.route('/quiz-questions', methods=['GET'])
def get_quiz_questions():
    """الحصول على أسئلة اختبار أسلوب التعلم"""
    try:
        with open('data/quiz_questions.json', 'r', encoding='utf-8') as f:
            quiz_data = json.load(f)
        return jsonify({'questions': quiz_data.get('questions', [])}), 200
    except Exception as e:
        print(f"Error loading quiz questions: {e}")
        return jsonify({'error': 'Failed to load quiz questions'}), 500

@learning_bp.route('/submit-quiz', methods=['POST'])
@jwt_required()
def submit_learning_quiz():
    """تقديم اختبار أسلوب التعلم وحفظ النتائج"""
    try:
        current_user = get_jwt_identity()
        user = User.query.filter_by(username=current_user).first()

        if not user:
            return jsonify({'error': 'المستخدم غير موجود'}), 404

        quiz_data = request.get_json()
        responses = quiz_data.get('responses', {})

        if not responses:
            return jsonify({'error': 'لم يتم تقديم أي إجابات'}), 400

        # حفظ الإجابات
        quiz_response = QuizResponse(
            user_id=user.id,
            quiz_type='learning_style'
        )
        quiz_response.set_responses(responses)
        db.session.add(quiz_response)

        # تحليل أسلوب التعلم
        scores, dominant_style = assessor.assess_learning_style(responses)

        # حفظ أو تحديث نتائج أسلوب التعلم
        learning_style = LearningStyle.query.filter_by(user_id=user.id).first()
        if not learning_style:
            learning_style = LearningStyle(user_id=user.id)

        learning_style.visual_score = scores.get('visual', 0)
        learning_style.auditory_score = scores.get('auditory', 0)
        learning_style.reading_writing_score = scores.get('reading_writing', 0)
        learning_style.kinesthetic_score = scores.get('kinesthetic', 0)
        learning_style.logical_score = scores.get('logical', 0)
        learning_style.social_score = scores.get('social', 0)
        learning_style.solitary_score = scores.get('solitary', 0)
        learning_style.dominant_style = dominant_style
        learning_style.assessment_date = datetime.utcnow()

        db.session.add(learning_style)
        db.session.commit()

        # إنتاج نصائح الدراسة وموارد التعلم
        study_tips = assessor.generate_study_tips(dominant_style)
        learning_plan = assessor.generate_learning_plan(dominant_style)
        course_suggestions = assessor.get_course_suggestions(dominant_style)

        return jsonify({
            'message': 'تم حفظ نتائج اختبار أسلوب التعلم بنجاح',
            'scores': scores,
            'dominant_style': dominant_style,
            'study_tips': study_tips,
            'learning_plan': learning_plan,
            'course_suggestions': course_suggestions,
            'arabic_style_names': {
                'visual': 'البصري',
                'auditory': 'السمعي',
                'reading_writing': 'القراءة والكتابة',
                'kinesthetic': 'الحسي الحركي',
                'logical': 'المنطقي',
                'social': 'الاجتماعي',
                'solitary': 'الفردي'
            }
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'حدث خطأ: {str(e)}'}), 500

@learning_bp.route('/results', methods=['GET'])
@jwt_required()
def get_learning_results():
    """الحصول على نتائج اختبار أسلوب التعلم وموارد الدراسة"""
    try:
        current_user = get_jwt_identity()
        user = User.query.filter_by(username=current_user).first()

        if not user:
            return jsonify({'error': 'المستخدم غير موجود'}), 404

        learning_style = LearningStyle.query.filter_by(user_id=user.id).first()

        if not learning_style:
            return jsonify({'error': 'لم يتم إجراء اختبار أسلوب التعلم بعد'}), 404

        scores = {
            'visual': learning_style.visual_score,
            'auditory': learning_style.auditory_score,
            'reading_writing': learning_style.reading_writing_score,
            'kinesthetic': learning_style.kinesthetic_score,
            'logical': learning_style.logical_score,
            'social': learning_style.social_score,
            'solitary': learning_style.solitary_score
        }

        # إنتاج نصائح الدراسة وموارد التعلم
        study_tips = assessor.generate_study_tips(learning_style.dominant_style)
        learning_plan = assessor.generate_learning_plan(learning_style.dominant_style)
        course_suggestions = assessor.get_course_suggestions(learning_style.dominant_style)

        return jsonify({
            'learning_style': learning_style.to_dict(),
            'study_tips': study_tips,
            'learning_plan': learning_plan,
            'course_suggestions': course_suggestions,
            'arabic_style_names': {
                'visual': 'البصري',
                'auditory': 'السمعي',
                'reading_writing': 'القراءة والكتابة',
                'kinesthetic': 'الحسي الحركي',
                'logical': 'المنطقي',
                'social': 'الاجتماعي',
                'solitary': 'الفردي'
            }
        }), 200

    except Exception as e:
        return jsonify({'error': f'حدث خطأ: {str(e)}'}), 500

@learning_bp.route('/progress', methods=['GET'])
@jwt_required()
def get_learning_progress():
    """الحصول على تقدم المستخدم في موارد التعلم"""
    try:
        current_user = get_jwt_identity()
        user = User.query.filter_by(username=current_user).first()

        if not user:
            return jsonify({'error': 'المستخدم غير موجود'}), 404

        progress_records = UserLearningProgress.query.filter_by(user_id=user.id).all()
        return jsonify([record.to_dict() for record in progress_records]), 200

    except Exception as e:
        return jsonify({'error': f'حدث خطأ: {str(e)}'}), 500

@learning_bp.route('/progress/<string:resource_id>', methods=['POST'])
@jwt_required()
def update_learning_progress(resource_id):
    """تحديث حالة تقدم المستخدم لمورد تعلم معين"""
    try:
        current_user = get_jwt_identity()
        user = User.query.filter_by(username=current_user).first()

        if not user:
            return jsonify({'error': 'المستخدم غير موجود'}), 404

        data = request.get_json()
        status = data.get('status')

        if status not in ['not_started', 'in_progress', 'completed']:
            return jsonify({'error': 'حالة غير صالحة'}), 400

        progress = UserLearningProgress.query.filter_by(user_id=user.id, resource_id=resource_id).first()

        if not progress:
            progress = UserLearningProgress(user_id=user.id, resource_id=resource_id)
            db.session.add(progress)
        
        progress.status = status
        if status == 'in_progress' and not progress.started_at:
            progress.started_at = datetime.utcnow()
        elif status == 'completed' and not progress.completed_at:
            progress.completed_at = datetime.utcnow()
        elif status == 'not_started':
            progress.started_at = None
            progress.completed_at = None

        db.session.commit()
        return jsonify({'message': 'تم تحديث التقدم بنجاح', 'progress': progress.to_dict()}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'حدث خطأ: {str(e)}'}), 500
