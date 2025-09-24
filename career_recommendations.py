import json
import os
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, User, LearningStyle, PersonalityTraits, Interest, CareerRecommendation
from datetime import datetime

# تحقق من وجود Google Generative AI
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

career_bp = Blueprint('career', __name__)

class CareerRecommendationEngine:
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

        # قاعدة بيانات المهن مع المتطلبات
        self.career_database = {
            "software_engineer": {
                "name": "مهندس برمجيات",
                "name_en": "Software Engineer",
                "required_traits": {
                    "logical_thinking": 0.8,
                    "technical_interest": 0.9,
                    "analytical_skills": 0.8,
                    "conscientiousness": 0.7
                },
                "learning_styles": ["logical", "visual", "kinesthetic"],
                "personality_fit": {"openness": 0.7, "conscientiousness": 0.8},
                "interests": ["technical"],
                "description": "تطوير وتصميم البرامج والتطبيقات",
                "skills": ["برمجة", "حل المشاكل", "تفكير منطقي", "عمل جماعي"]
            },
            "data_scientist": {
                "name": "عالم بيانات",
                "name_en": "Data Scientist",
                "required_traits": {
                    "analytical_skills": 0.9,
                    "mathematical_thinking": 0.8,
                    "technical_interest": 0.8,
                    "research_oriented": 0.7
                },
                "learning_styles": ["logical", "reading_writing", "visual"],
                "personality_fit": {"openness": 0.8, "conscientiousness": 0.7},
                "interests": ["technical", "analytical"],
                "description": "تحليل البيانات واستخراج الأنماط والمعلومات",
                "skills": ["إحصاء", "برمجة", "تحليل البيانات", "الذكاء الاصطناعي"]
            },
            "teacher": {
                "name": "معلم/أستاذ",
                "name_en": "Teacher",
                "required_traits": {
                    "social_skills": 0.9,
                    "communication": 0.9,
                    "patience": 0.8,
                    "empathy": 0.8
                },
                "learning_styles": ["social", "auditory", "reading_writing"],
                "personality_fit": {"extraversion": 0.6, "agreeableness": 0.8},
                "interests": ["social"],
                "description": "تعليم وتربية الطلاب ونقل المعرفة",
                "skills": ["تواصل", "صبر", "تخطيط", "إدارة الصف"]
            },
            "graphic_designer": {
                "name": "مصمم جرافيك",
                "name_en": "Graphic Designer",
                "required_traits": {
                    "creativity": 0.9,
                    "visual_skills": 0.9,
                    "artistic_sense": 0.8,
                    "attention_to_detail": 0.7
                },
                "learning_styles": ["visual", "kinesthetic", "solitary"],
                "personality_fit": {"openness": 0.9, "conscientiousness": 0.6},
                "interests": ["creative"],
                "description": "تصميم المواد البصرية والإعلانية",
                "skills": ["تصميم", "إبداع", "برامج التصميم", "حس فني"]
            },
            "psychologist": {
                "name": "طبيب نفسي/أخصائي نفسي",
                "name_en": "Psychologist",
                "required_traits": {
                    "empathy": 0.9,
                    "listening_skills": 0.9,
                    "analytical_thinking": 0.7,
                    "patience": 0.8
                },
                "learning_styles": ["social", "reading_writing", "auditory"],
                "personality_fit": {"agreeableness": 0.8, "openness": 0.7},
                "interests": ["social", "analytical"],
                "description": "مساعدة الأشخاص في حل مشاكلهم النفسية",
                "skills": ["تعاطف", "استماع", "تحليل", "علاج نفسي"]
            },
            "business_analyst": {
                "name": "محلل أعمال",
                "name_en": "Business Analyst",
                "required_traits": {
                    "analytical_thinking": 0.8,
                    "problem_solving": 0.8,
                    "communication": 0.7,
                    "business_acumen": 0.7
                },
                "learning_styles": ["logical", "reading_writing", "social"],
                "personality_fit": {"conscientiousness": 0.7, "extraversion": 0.6},
                "interests": ["analytical", "social"],
                "description": "تحليل العمليات التجارية وتحسينها",
                "skills": ["تحليل", "تخطيط", "إدارة المشاريع", "تواصل"]
            },
            "mechanical_engineer": {
                "name": "مهندس ميكانيكي",
                "name_en": "Mechanical Engineer",
                "required_traits": {
                    "technical_thinking": 0.8,
                    "problem_solving": 0.8,
                    "mathematical_skills": 0.7,
                    "practical_application": 0.8
                },
                "learning_styles": ["kinesthetic", "logical", "visual"],
                "personality_fit": {"conscientiousness": 0.8, "openness": 0.7},
                "interests": ["technical"],
                "description": "تصميم وتطوير الآلات والأنظمة الميكانيكية",
                "skills": ["هندسة", "رياضيات", "تصميم", "حل المشاكل"]
            },
            "artist": {
                "name": "فنان",
                "name_en": "Artist",
                "required_traits": {
                    "creativity": 0.9,
                    "artistic_vision": 0.9,
                    "originality": 0.8,
                    "patience": 0.7
                },
                "learning_styles": ["visual", "kinesthetic", "solitary"],
                "personality_fit": {"openness": 0.9, "extraversion": 0.4},
                "interests": ["creative"],
                "description": "إبداع الأعمال الفنية والتعبيرية",
                "skills": ["رسم", "إبداع", "تعبير فني", "تقنيات فنية"]
            }
        }

    def calculate_career_match(self, user_profile):
        """حساب درجة التطابق بين المستخدم والمهن المختلفة"""
        learning_style = user_profile.get('learning_style', {})
        personality = user_profile.get('personality', {})
        interests = user_profile.get('interests', {})

        career_scores = []

        for career_id, career_data in self.career_database.items():
            total_score = 0.0
            factor_count = 0
            compatibility_details = {}

            # 1. تقييم توافق نمط التعلم (30%)
            learning_compatibility = 0
            if learning_style:
                for style in career_data.get('learning_styles', []):
                    style_score = learning_style.get(f'{style}_score', 0)
                    learning_compatibility += style_score / 100

                if career_data.get('learning_styles'):
                    learning_compatibility /= len(career_data['learning_styles'])
                    total_score += learning_compatibility * 0.3
                    factor_count += 1
                    compatibility_details['learning_style'] = round(learning_compatibility * 100, 2)

            # 2. تقييم توافق الشخصية (40%)
            personality_compatibility = 0
            if personality:
                for trait, required_score in career_data.get('personality_fit', {}).items():
                    if trait in personality:
                        actual_score = personality[trait] / 100
                        # حساب التوافق (كلما قل الفرق، زاد التوافق)
                        compatibility = 1 - abs(actual_score - required_score)
                        personality_compatibility += max(0, compatibility)

                if career_data.get('personality_fit'):
                    personality_compatibility /= len(career_data['personality_fit'])
                    total_score += personality_compatibility * 0.4
                    factor_count += 1
                    compatibility_details['personality'] = round(personality_compatibility * 100, 2)

            # 3. تقييم توافق الاهتمامات (30%)
            interest_compatibility = 0
            if interests:
                parsed_interests = interests.get('parsed_interests', {})
                career_interests = career_data.get('interests', [])

                for career_interest in career_interests:
                    if career_interest in parsed_interests:
                        interest_list = parsed_interests[career_interest]
                        if isinstance(interest_list, list) and len(interest_list) > 0:
                            interest_compatibility += 1

                if career_interests:
                    interest_compatibility /= len(career_interests)
                    total_score += interest_compatibility * 0.3
                    factor_count += 1
                    compatibility_details['interests'] = round(interest_compatibility * 100, 2)

            # حساب الدرجة النهائية
            if factor_count > 0:
                final_score = (total_score / factor_count) * 100
                career_scores.append({
                    'career_id': career_id,
                    'name': career_data['name'],
                    'name_en': career_data['name_en'],
                    'score': round(final_score, 2),
                    'description': career_data['description'],
                    'skills': career_data['skills'],
                    'compatibility_details': compatibility_details
                })

        # ترتيب النتائج حسب الدرجة
        career_scores.sort(key=lambda x: x['score'], reverse=True)
        return career_scores

    def generate_detailed_recommendations_with_ai(self, user_profile, top_careers):
        """إنتاج توصيات مفصلة باستخدام الذكاء الاصطناعي"""
        if not self.gemini_model or not top_careers:
            return self.generate_basic_recommendations(user_profile, top_careers)

        # تجهيز معلومات المستخدم
        dominant_learning_style = user_profile.get('dominant_learning_style', 'غير محدد')
        personality_summary = self.get_personality_summary(user_profile.get('personality', {}))
        interests_summary = self.get_interests_summary(user_profile.get('interests', {}))

        careers_info = []
        for career in top_careers[:3]:
            careers_info.append(f"- {career['name']} (درجة التوافق: {career['score']}%)")

        careers_text = "\n".join(careers_info)

        prompt = f"""
        بناءً على التحليل التالي للمستخدم:

        **ملف المستخدم:**
        - نمط التعلم المهيمن: {dominant_learning_style}
        - ملخص الشخصية: {personality_summary}
        - الاهتمامات الرئيسية: {interests_summary}

        **المهن المقترحة:**
        {careers_text}

        قدم توصيات مفصلة ومفيدة تتضمن:

        1. **شرح التوافق**: لماذا هذه المهن مناسبة لهذا الشخص
        2. **المهارات المطلوبة**: المهارات الأساسية اللازمة للنجاح في هذه المجالات
        3. **خطة التطوير**: خطوات عملية للتحضير لهذه المجالات
        4. **نصائح للنجاح**: نصائح محددة بناءً على نمط التعلم والشخصية

        اكتب الإجابة باللغة العربية بشكل واضح ومنظم ومحفز للمستخدم.
        """

        try:
            response = self.gemini_model.generate_content(prompt)
            return response.text
        except Exception as e:
            print(f"خطأ في إنتاج التوصيات بواسطة AI: {e}")
            return self.generate_basic_recommendations(user_profile, top_careers)

    def generate_basic_recommendations(self, user_profile, top_careers):
        """إنتاج توصيات أساسية بدون AI"""
        if not top_careers:
            return "لم يتم العثور على مهن مناسبة. يرجى إكمال جميع التقييمات أولاً."

        recommendations = "## التوصيات المهنية\n\n"

        recommendations += "### المهن المقترحة:\n"
        for i, career in enumerate(top_careers[:3], 1):
            recommendations += f"{i}. **{career['name']}** (درجة التوافق: {career['score']}%)\n"
            recommendations += f"   - الوصف: {career['description']}\n"
            recommendations += f"   - المهارات المطلوبة: {', '.join(career['skills'])}\n\n"

        recommendations += "### نصائح للتطوير:\n"
        recommendations += "- طور المهارات المطلوبة للمهن المقترحة\n"
        recommendations += "- ابحث عن فرص التدريب والخبرة العملية\n"
        recommendations += "- تواصل مع محترفين في هذه المجالات\n"
        recommendations += "- استمر في التعلم والتطوير المستمر\n"

        return recommendations

    def get_personality_summary(self, personality):
        """الحصول على ملخص الشخصية"""
        if not personality:
            return "غير محدد"

        traits = []
        trait_names = {
            'openness': 'منفتح على التجارب',
            'conscientiousness': 'منضبط ومنظم',
            'extraversion': 'اجتماعي ونشيط',
            'agreeableness': 'متعاون ولطيف',
            'neuroticism': 'حساس عاطفياً'
        }

        for trait, score in personality.items():
            if isinstance(score, (int, float)) and score > 60:
                traits.append(trait_names.get(trait, trait))

        return ', '.join(traits) if traits else "متوازن"

    def get_interests_summary(self, interests):
        """الحصول على ملخص الاهتمامات"""
        if not interests or not interests.get('parsed_interests'):
            return "غير محددة"

        parsed = interests['parsed_interests']
        summary = []

        for category, items in parsed.items():
            if isinstance(items, list) and len(items) > 0:
                category_names = {
                    'technical': 'تقنية',
                    'creative': 'إبداعية',
                    'social': 'اجتماعية',
                    'analytical': 'تحليلية'
                }
                summary.append(category_names.get(category, category))

        return ', '.join(summary) if summary else "متنوعة"

# إنشاء مثيل من محرك التوصيات
recommendation_engine = CareerRecommendationEngine()

@career_bp.route('/generate-recommendations', methods=['POST'])
@jwt_required()
def generate_career_recommendations():
    """إنتاج التوصيات المهنية للمستخدم"""
    try:
        current_user = get_jwt_identity()
        user = User.query.filter_by(username=current_user).first()

        if not user:
            return jsonify({'error': 'المستخدم غير موجود'}), 404

        # جمع بيانات المستخدم
        learning_style = LearningStyle.query.filter_by(user_id=user.id).first()
        personality = PersonalityTraits.query.filter_by(user_id=user.id).first()
        interests = Interest.query.filter_by(user_id=user.id).first()

        # التحقق من اكتمال التقييمات
        missing_assessments = []
        if not learning_style:
            missing_assessments.append('اختبار أسلوب التعلم')
        if not personality:
            missing_assessments.append('تقييم الشخصية')
        if not interests:
            missing_assessments.append('تقييم الاهتمامات')

        if missing_assessments:
            return jsonify({
                'error': 'يرجى إكمال التقييمات المطلوبة أولاً',
                'missing_assessments': missing_assessments
            }), 400

        # تجهيز ملف المستخدم
        user_profile = {
            'learning_style': learning_style.to_dict() if learning_style else {},
            'personality': personality.to_dict() if personality else {},
            'interests': interests.to_dict() if interests else {},
            'dominant_learning_style': learning_style.dominant_style if learning_style else None
        }

        # إنتاج التوصيات
        career_matches = recommendation_engine.calculate_career_match(user_profile)
        detailed_recommendations = recommendation_engine.generate_detailed_recommendations_with_ai(
            user_profile, career_matches
        )

        # حفظ التوصيات في قاعدة البيانات
        recommendation_record = CareerRecommendation(
            user_id=user.id,
            reasoning=detailed_recommendations
        )
        recommendation_record.set_recommended_careers(career_matches[:5])
        recommendation_record.set_confidence_scores([match['score'] for match in career_matches[:5]])

        db.session.add(recommendation_record)
        db.session.commit()

        return jsonify({
            'message': 'تم إنتاج التوصيات المهنية بنجاح',
            'career_matches': career_matches[:5],
            'detailed_analysis': detailed_recommendations,
            'user_profile_summary': {
                'dominant_learning_style': learning_style.dominant_style,
                'personality_summary': recommendation_engine.get_personality_summary(
                    personality.to_dict() if personality else {}
                ),
                'interests_summary': recommendation_engine.get_interests_summary(
                    interests.to_dict() if interests else {}
                )
            }
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'حدث خطأ: {str(e)}'}), 500

@career_bp.route('/recommendations-history', methods=['GET'])
@jwt_required()
def get_recommendations_history():
    """الحصول على تاريخ التوصيات للمستخدم"""
    try:
        current_user = get_jwt_identity()
        user = User.query.filter_by(username=current_user).first()

        if not user:
            return jsonify({'error': 'المستخدم غير موجود'}), 404

        recommendations = CareerRecommendation.query.filter_by(
            user_id=user.id
        ).order_by(CareerRecommendation.created_at.desc()).all()

        history = []
        for rec in recommendations:
            history.append({
                'id': rec.id,
                'created_at': rec.created_at.isoformat(),
                'recommended_careers': rec.get_recommended_careers(),
                'confidence_scores': rec.get_confidence_scores(),
                'reasoning': rec.reasoning
            })

        return jsonify({'recommendations_history': history}), 200

    except Exception as e:
        return jsonify({'error': f'حدث خطأ: {str(e)}'}), 500

@career_bp.route('/career-details/<career_id>', methods=['GET'])
def get_career_details(career_id):
    """الحصول على تفاصيل مهنة محددة"""
    try:
        career_info = recommendation_engine.career_database.get(career_id)

        if not career_info:
            return jsonify({'error': 'المهنة غير موجودة'}), 404

        return jsonify({'career_details': career_info}), 200

    except Exception as e:
        return jsonify({'error': f'حدث خطأ: {str(e)}'}), 500

@career_bp.route('/all-careers', methods=['GET'])
def get_all_careers():
    """الحصول على قائمة بجميع المهن المتاحة"""
    try:
        careers_list = []
        for career_id, career_data in recommendation_engine.career_database.items():
            careers_list.append({
                'id': career_id,
                'name': career_data['name'],
                'name_en': career_data['name_en'],
                'description': career_data['description'],
                'skills': career_data['skills']
            })

        return jsonify({'careers': careers_list}), 200

    except Exception as e:
        return jsonify({'error': f'حدث خطأ: {str(e)}'}), 500
