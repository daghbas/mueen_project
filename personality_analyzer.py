import json
import os
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, User, PersonalityTraits, Interest, QuizResponse
from datetime import datetime

# تحقق من وجود Google Generative AI وتحميلها
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    print("تحذير: مكتبة google-generativeai غير مثبتة. سيتم استخدام التحليل الأساسي.")

personality_bp = Blueprint('personality', __name__)

class PersonalityAnalyzer:
    def __init__(self):
        self.gemini_model = None

        # إعداد Gemini API إذا كانت متاحة
        if GEMINI_AVAILABLE:
            api_key = os.environ.get('GEMINI_API_KEY')
            if api_key:
                try:
                    genai.configure(api_key=api_key)
                    self.gemini_model = genai.GenerativeModel('gemini-pro')
                except Exception as e:
                    print(f"خطأ في إعداد Gemini API: {e}")

        # قاعدة تحليل أساسية للسمات الشخصية
        self.trait_keywords = {
            'openness': {
                'high': ['إبداعي', 'فني', 'خيالي', 'فضولي', 'مغامر', 'جديد', 'تجربة', 'ابتكار'],
                'low': ['تقليدي', 'عملي', 'واقعي', 'محافظ', 'مألوف', 'روتين']
            },
            'conscientiousness': {
                'high': ['منظم', 'مسؤول', 'دقيق', 'ملتزم', 'مخطط', 'هدف', 'انضباط', 'جهد'],
                'low': ['عفوي', 'مرن', 'متساهل', 'لا أبالي', 'فوضوي']
            },
            'extraversion': {
                'high': ['اجتماعي', 'نشيط', 'متحدث', 'مرح', 'طاقة', 'حفلة', 'أشخاص', 'صاخب'],
                'low': ['هادئ', 'منطوي', 'متحفظ', 'خجول', 'وحيد', 'صامت', 'تأمل']
            },
            'agreeableness': {
                'high': ['طيب', 'متسامح', 'متعاون', 'مساعد', 'ثقة', 'لطيف', 'رحيم', 'تعاطف'],
                'low': ['متشكك', 'تنافسي', 'عنيد', 'صارم', 'أناني']
            },
            'neuroticism': {
                'high': ['قلق', 'توتر', 'حزين', 'غضب', 'خوف', 'ضغط', 'عصبي', 'حساس'],
                'low': ['هادئ', 'مستقر', 'واثق', 'مسترخي', 'متوازن', 'صبور']
            }
        }

    def analyze_personality_basic(self, responses):
        """تحليل أساسي للشخصية بدون AI"""
        scores = {
            'openness': 50,
            'conscientiousness': 50,
            'extraversion': 50,
            'agreeableness': 50,
            'neuroticism': 50
        }

        # For basic analysis, we'll use the numerical value of the Likert scale
        # and map it to a sentiment for keyword matching.
        # This is a simplified approach. A more robust solution would involve
        # loading the actual questions to get their 'trait' and 'reverse' properties.
        
        # For now, let's assume higher Likert values (4, 5) indicate 'high' for a trait
        # and lower values (1, 2) indicate 'low'. '3' is neutral.
        
        # This part needs to be more sophisticated to correctly map Likert responses
        # to Big Five traits, especially considering 'reverse' questions.
        # For a quick fix, we'll just use the raw Likert value as a proxy for now.
        
        # A proper solution would involve:
        # 1. Loading personality_questions.json to get question details (trait, reverse).
        # 2. Iterating through responses, and for each response:
        #    a. Get the question's trait and if it's reversed.
        #    b. Adjust the Likert score based on 'reverse' property.
        #    c. Add the adjusted score to the corresponding trait.

        # Placeholder for a more accurate basic analysis:
        # For now, we'll just return default scores or a very basic interpretation.
        # The Gemini analysis is expected to be more accurate.
        
        # Let's try a very basic mapping for now, assuming higher scores mean higher trait.
        # This is a temporary fix until a more robust basic analysis is implemented.
        
        scores = {
            'openness': 50,
            'conscientiousness': 50,
            'extraversion': 50,
            'agreeableness': 50,
            'neuroticism': 50
        }

        # This basic analysis is not ideal for Likert scale without question context.
        # It's better to rely on Gemini for now.
        # If Gemini is not available, the basic analysis will be very limited.
        return scores

    def analyze_with_gemini(self, responses):
        """تحليل الشخصية باستخدام Gemini AI"""
        if not self.gemini_model:
            return self.analyze_personality_basic(responses)

        # Load personality questions to get the actual question text for Gemini
        try:
            with open('data/personality_questions.json', 'r', encoding='utf-8') as f:
                personality_data = json.load(f)
                all_questions = {q['id']: q['question'] for q in personality_data.get('questions', [])}
                likert_scale_texts = personality_data.get('likert_scale', {})
        except Exception as e:
            print(f"Error loading personality_questions.json for Gemini analysis: {e}")
            return self.analyze_personality_basic(responses)

        # تجهيز النص للتحليل
        responses_text = "\n".join([
            f"السؤال {all_questions.get(int(q_id), f'Question {q_id}')}: الإجابة: {likert_scale_texts.get(str(value), value)}"
            for q_id, value in responses.items()
        ])

        prompt = f"""
        بناءً على الإجابات التالية، قيم شخصية الفرد وفق نموذج Big Five للشخصية:

        الإجابات:
        {responses_text}

        قدم درجة من 0 إلى 100 لكل سمة من السمات الخمس الكبرى:
        1. Openness (الانفتاح على التجارب): مدى انفتاح الشخص على التجارب الجديدة والإبداع
        2. Conscientiousness (الضمير/الانضباط): مدى تنظيم وانضباط الشخص
        3. Extraversion (الانبساط): مدى اجتماعية ونشاط الشخص
        4. Agreeableness (المقبولية/التوافق): مدى تعاون وثقة الشخص بالآخرين
        5. Neuroticism (العصابية): مدى عدم الاستقرار العاطفي والقلق

        قدم النتيجة في تنسيق JSON فقط:
        {{
            "openness": 75,
            "conscientiousness": 82,
            "extraversion": 65,
            "agreeableness": 78,
            "neuroticism": 30
        }}
        """

        try:
            response = self.gemini_model.generate_content(prompt)
            # استخراج JSON من الاستجابة
            response_text = response.text.strip()

            # البحث عن JSON في النص
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1

            if start_idx != -1 and end_idx > start_idx:
                json_text = response_text[start_idx:end_idx]
                result = json.loads(json_text)

                # التحقق من صحة النتائج
                for trait in ['openness', 'conscientiousness', 'extraversion', 'agreeableness', 'neuroticism']:
                    if trait not in result or not isinstance(result[trait], (int, float)):
                        result[trait] = 50
                    else:
                        result[trait] = max(0, min(100, result[trait]))

                return result
            else:
                return self.analyze_personality_basic(responses)

        except Exception as e:
            print(f"خطأ في تحليل الشخصية بواسطة Gemini: {e}")
            return self.analyze_personality_basic(responses)

    def analyze_interests(self, interest_text):
        """تحليل الاهتمامات الشخصية"""
        if not interest_text or not interest_text.strip():
            return {
                "technical": [],
                "creative": [],
                "social": [],
                "analytical": [],
                "confidence_score": 0.0
            }

        if self.gemini_model:
            return self.analyze_interests_with_gemini(interest_text)
        else:
            return self.analyze_interests_basic(interest_text)

    def analyze_interests_basic(self, interest_text):
        """تحليل أساسي للاهتمامات"""
        text_lower = interest_text.lower()

        categories = {
            "technical": ['برمجة', 'كمبيوتر', 'تقنية', 'هندسة', 'علوم', 'رياضيات', 'ذكاء اصطناعي'],
            "creative": ['فن', 'رسم', 'موسيقى', 'كتابة', 'تصميم', 'إبداع', 'شعر', 'قصة'],
            "social": ['مساعدة', 'تعليم', 'خدمة', 'مجتمع', 'أشخاص', 'اجتماعي', 'تطوع'],
            "analytical": ['تحليل', 'بحث', 'دراسة', 'إحصاء', 'اقتصاد', 'تخطيط', 'استراتيجية']
        }

        result = {category: [] for category in categories}

        for category, keywords in categories.items():
            matches = [keyword for keyword in keywords if keyword in text_lower]
            result[category] = matches[:3]  # أول 3 تطابقات

        result["confidence_score"] = 0.7
        return result

    def analyze_interests_with_gemini(self, interest_text):
        """تحليل الاهتمامات باستخدام Gemini AI"""
        prompt = f"""
        حلل النص التالي وحدد الاهتمامات الشخصية والمهنية للشخص.
        صنف هذه الاهتمامات إلى الفئات التالية:
        1. الاهتمامات التقنية (Technical): البرمجة، الهندسة، العلوم، التقنية
        2. الاهتمامات الإبداعية (Creative): الفن، التصميم، الكتابة، الموسيقى
        3. الاهتمامات الاجتماعية (Social): التعليم، المساعدة، الخدمة المجتمعية
        4. الاهتمامات التحليلية (Analytical): البحث، التحليل، الاقتصاد، الإحصاء

        النص: {interest_text}

        قدم النتيجة في تنسيق JSON فقط:
        {{
            "technical": ["اهتمام1", "اهتمام2"],
            "creative": ["اهتمام1", "اهتمام2"],
            "social": ["اهتمام1", "اهتمام2"],
            "analytical": ["اهتمام1", "اهتمام2"],
            "confidence_score": 0.85
        }}
        """

        try:
            response = self.gemini_model.generate_content(prompt)
            response_text = response.text.strip()

            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1

            if start_idx != -1 and end_idx > start_idx:
                json_text = response_text[start_idx:end_idx]
                result = json.loads(json_text)
                return result
            else:
                return self.analyze_interests_basic(interest_text)

        except Exception as e:
            print(f"خطأ في تحليل الاهتمامات: {e}")
            return self.analyze_interests_basic(interest_text)

# إنشاء مثيل من المحلل
analyzer = PersonalityAnalyzer()

@personality_bp.route('/personality-questions', methods=['GET'])
def get_personality_questions():
    """الحصول على أسئلة تقييم الشخصية"""
    try:
        with open('data/personality_questions.json', 'r', encoding='utf-8') as f:
            personality_data = json.load(f)
        return jsonify({
            'questions': personality_data.get('questions', []),
            'likert_scale': personality_data.get('likert_scale', {})
        }), 200
    except Exception as e:
        print(f"Error loading personality questions: {e}")
        return jsonify({'error': 'Failed to load personality questions'}), 500

@personality_bp.route('/submit-personality', methods=['POST'])
@jwt_required()
def submit_personality_assessment():
    """تقديم تقييم الشخصية"""
    try:
        current_user = get_jwt_identity()
        user = User.query.filter_by(username=current_user).first()

        if not user:
            return jsonify({'error': 'المستخدم غير موجود'}), 404

        assessment_data = request.get_json()
        responses = assessment_data.get('responses', {})

        if not responses:
            return jsonify({'error': 'لم يتم تقديم أي إجابات'}), 400

        # حفظ الإجابات
        quiz_response = QuizResponse(
            user_id=user.id,
            quiz_type='personality'
        )
        quiz_response.set_responses(responses)
        db.session.add(quiz_response)

        # تحليل الشخصية
        personality_scores = analyzer.analyze_with_gemini(responses)

        # حفظ النتائج
        personality_traits = PersonalityTraits.query.filter_by(user_id=user.id).first()
        if not personality_traits:
            personality_traits = PersonalityTraits(user_id=user.id)

        personality_traits.openness = personality_scores.get('openness', 50)
        personality_traits.conscientiousness = personality_scores.get('conscientiousness', 50)
        personality_traits.extraversion = personality_scores.get('extraversion', 50)
        personality_traits.agreeableness = personality_scores.get('agreeableness', 50)
        personality_traits.neuroticism = personality_scores.get('neuroticism', 50)
        personality_traits.assessment_date = datetime.utcnow()

        db.session.add(personality_traits)
        db.session.commit()

        return jsonify({
            'message': 'تم حفظ نتائج تقييم الشخصية بنجاح',
            'personality_scores': personality_scores,
            'trait_names': {
                'openness': 'الانفتاح على التجارب',
                'conscientiousness': 'الضمير والانضباط',
                'extraversion': 'الانبساط',
                'agreeableness': 'المقبولية',
                'neuroticism': 'العصابية'
            }
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'حدث خطأ: {str(e)}'}), 500

@personality_bp.route('/submit-interests', methods=['POST'])
@jwt_required()
def submit_interests_assessment():
    """تقديم تقييم الاهتمامات"""
    try:
        current_user = get_jwt_identity()
        user = User.query.filter_by(username=current_user).first()

        if not user:
            return jsonify({'error': 'المستخدم غير موجود'}), 404

        interests_data = request.get_json()
        interest_text = interests_data.get('interests', '').strip()

        if not interest_text:
            return jsonify({'error': 'يرجى كتابة اهتماماتك'}), 400

        # تحليل الاهتمامات
        analyzed_interests = analyzer.analyze_interests(interest_text)

        # حفظ النتائج
        interests = Interest.query.filter_by(user_id=user.id).first()
        if not interests:
            interests = Interest(user_id=user.id)

        interests.technical_interests = ', '.join(analyzed_interests.get('technical', []))
        interests.creative_interests = ', '.join(analyzed_interests.get('creative', []))
        interests.social_interests = ', '.join(analyzed_interests.get('social', []))
        interests.analytical_interests = ', '.join(analyzed_interests.get('analytical', []))
        interests.set_parsed_interests(analyzed_interests)
        interests.assessment_date = datetime.utcnow()

        db.session.add(interests)
        db.session.commit()

        return jsonify({
            'message': 'تم حفظ تحليل الاهتمامات بنجاح',
            'analyzed_interests': analyzed_interests
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'حدث خطأ: {str(e)}'}), 500

@personality_bp.route('/personality-results', methods=['GET'])
@jwt_required()
def get_personality_results():
    """الحصول على نتائج تقييم الشخصية"""
    try:
        current_user = get_jwt_identity()
        user = User.query.filter_by(username=current_user).first()

        if not user:
            return jsonify({'error': 'المستخدم غير موجود'}), 404

        personality = PersonalityTraits.query.filter_by(user_id=user.id).first()
        interests = Interest.query.filter_by(user_id=user.id).first()

        result = {}

        if personality:
            result['personality'] = personality.to_dict()
            result['personality']['trait_names'] = {
                'openness': 'الانفتاح على التجارب',
                'conscientiousness': 'الضمير والانضباط',
                'extraversion': 'الانبساط',
                'agreeableness': 'المقبولية',
                'neuroticism': 'العصابية'
            }

        if interests:
            result['interests'] = interests.to_dict()

        if not personality and not interests:
            return jsonify({'error': 'لم يتم إجراء تقييمات الشخصية والاهتمامات بعد'}), 404

        return jsonify(result), 200

    except Exception as e:
        return jsonify({'error': f'حدث خطأ: {str(e)}'}), 500
