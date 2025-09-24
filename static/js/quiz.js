// Quiz JavaScript for Mueen Platform

class QuizManager {
    constructor(quizType) {
        this.quizType = quizType;
        this.questions = [];
        this.currentQuestionIndex = 0;
        this.responses = {};
        this.isSubmitting = false;
    }

    async loadQuestions() {
        try {
            let endpoint;
            switch (this.quizType) {
                case 'learning_style':
                    endpoint = '/api/learning/quiz-questions';
                    break;
                case 'personality':
                    endpoint = '/api/personality/personality-questions';
                    break;
                default:
                    throw new Error('نوع الاختبار غير معروف');
            }

            const response = await Mueen.apiRequest(endpoint);
            this.questions = response.questions || [];
            if (this.quizType === 'personality') {
                this.likertScale = response.likert_scale || {};
            }
            return this.questions;
        } catch (error) {
            console.error('Error loading questions:', error);
            Mueen.showAlert(error.message || 'حدث خطأ في تحميل الأسئلة', 'danger');
            return [];
        } finally {
            this.hideLoadingSpinner();
        }
    }

    hideLoadingSpinner() {
        const questionContainer = document.getElementById('questionContainer');
        if (questionContainer) {
            const spinner = questionContainer.querySelector('.spinner-border');
            const loadingText = questionContainer.querySelector('p.mt-3.text-muted');
            if (spinner) spinner.remove();
            if (loadingText) loadingText.remove();
        }
    }

    displayQuestion() {
        const questionContainer = document.getElementById('questionContainer');
        const progressContainer = document.getElementById('progressContainer');
        
        if (!questionContainer) return; // Ensure container exists

        // Clear any existing loading indicators
        this.hideLoadingSpinner();

        if (this.questions.length === 0) {
            questionContainer.innerHTML = `
                <div class="text-center py-5">
                    <p class="mt-3 text-muted">لا توجد أسئلة متاحة حالياً. يرجى المحاولة لاحقاً.</p>
                </div>
            `;
            this.updateNavigationButtons(); // Disable buttons if no questions
            return;
        }

        const currentQuestion = this.questions[this.currentQuestionIndex];
        
        // Update progress
        Mueen.updateProgress(this.currentQuestionIndex + 1, this.questions.length, 'progressContainer');

        // Build question HTML
        let questionHTML = `
            <div class="question-card fade-in-up">
                <h4 class="question-title mb-4">
                    <span class="badge bg-primary me-2">${this.currentQuestionIndex + 1}</span>
                    ${currentQuestion.question}
                </h4>
        `;

        // Build options based on question type
        if (currentQuestion.type === 'multiple_choice') {
            questionHTML += this.buildMultipleChoiceOptions(currentQuestion);
        } else if (currentQuestion.type === 'likert') {
            questionHTML += this.buildLikertScale(currentQuestion);
        }

        questionHTML += '</div>';
        
        questionContainer.innerHTML = questionHTML;
        this.setupEventListeners();
    }

    buildMultipleChoiceOptions(question) {
        let optionsHTML = '<div class="options-container">';
        
        question.options.forEach((option, index) => {
            const isSelected = this.responses[question.id] === option.value;
            optionsHTML += `
                <div class="option-item ${isSelected ? 'selected' : ''}"
                     data-value="${option.value}">
                    <div class="d-flex align-items-center">
                        <div class="option-number bg-light rounded-circle d-flex align-items-center justify-content-center me-3">
                            ${index + 1}
                        </div>
                        <div class="option-text">${option.text}</div>
                    </div>
                </div>
            `;
        });
        
        optionsHTML += '</div>';
        return optionsHTML;
    }

    buildLikertScale(question) {
        const scale = this.likertScale || {
            '1': 'أختلف بشدة',
            '2': 'أختلف',
            '3': 'محايد',
            '4': 'أوافق',
            '5': 'أوافق بشدة'
        };

        let scaleHTML = '<div class="likert-scale">';
        
        Object.entries(scale).forEach(([value, text]) => {
            const isSelected = this.responses[question.id] === value;
            scaleHTML += `
                <div class="likert-option ${isSelected ? 'selected' : ''}" data-value="${value}">
                    <div class="likert-number">${value}</div>
                    <div class="likert-text">${text}</div>
                </div>
            `;
        });
        
        scaleHTML += '</div>';
        return scaleHTML;
    }

    setupEventListeners() {
        // Multiple choice options
        const optionItems = document.querySelectorAll('.option-item');
        optionItems.forEach(item => {
            item.addEventListener('click', () => {
                this.selectOption(item);
            });
        });

        // Likert scale options
        const likertOptions = document.querySelectorAll('.likert-option');
        likertOptions.forEach(option => {
            option.addEventListener('click', () => {
                this.selectLikertOption(option);
            });
        });

        // Navigation buttons
        const prevBtn = document.getElementById('prevBtn');
        const nextBtn = document.getElementById('nextBtn');
        const submitBtn = document.getElementById('submitBtn');

        if (prevBtn) {
            prevBtn.addEventListener('click', () => this.previousQuestion());
        }
        
        if (nextBtn) {
            nextBtn.addEventListener('click', () => this.nextQuestion());
        }
        
        if (submitBtn) {
            submitBtn.addEventListener('click', () => this.submitQuiz());
        }
    }

    selectOption(optionElement) {
        const questionId = this.questions[this.currentQuestionIndex].id;
        const value = optionElement.dataset.value;

        // Remove selection from all options
        document.querySelectorAll('.option-item').forEach(item => {
            item.classList.remove('selected');
        });

        // Select current option
        optionElement.classList.add('selected');
        this.responses[questionId] = value;

        // Enable next button
        this.updateNavigationButtons();
    }

    selectLikertOption(optionElement) {
        const questionId = this.questions[this.currentQuestionIndex].id;
        const value = optionElement.dataset.value;

        // Remove selection from all options
        document.querySelectorAll('.likert-option').forEach(item => {
            item.classList.remove('selected');
        });

        // Select current option
        optionElement.classList.add('selected');
        this.responses[questionId] = value;

        // Enable next button
        this.updateNavigationButtons();
    }

    updateNavigationButtons() {
        const prevBtn = document.getElementById('prevBtn');
        const nextBtn = document.getElementById('nextBtn');
        const submitBtn = document.getElementById('submitBtn');

        // Previous button
        if (prevBtn) {
            prevBtn.disabled = this.currentQuestionIndex === 0;
        }

        // Next/Submit buttons
        const hasAnswer = this.responses[this.questions[this.currentQuestionIndex].id] !== undefined;
        
        if (nextBtn && submitBtn) {
            const isLastQuestion = this.currentQuestionIndex === this.questions.length - 1;
            
            nextBtn.style.display = isLastQuestion ? 'none' : 'inline-block';
            submitBtn.style.display = isLastQuestion ? 'inline-block' : 'none';
            
            nextBtn.disabled = !hasAnswer;
            submitBtn.disabled = !hasAnswer;
        }
    }

    previousQuestion() {
        if (this.currentQuestionIndex > 0) {
            this.currentQuestionIndex--;
            this.displayQuestion();
        }
    }

    nextQuestion() {
        if (this.currentQuestionIndex < this.questions.length - 1) {
            this.currentQuestionIndex++;
            this.displayQuestion();
        }
    }

    async submitQuiz() {
        if (this.isSubmitting) return;
        
        this.isSubmitting = true;
        
        try {
            const submitBtn = document.getElementById('submitBtn');
            if (submitBtn) {
                submitBtn.disabled = true;
                submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>جاري التقديم...';
            }

            let endpoint, payload;
            
            switch (this.quizType) {
                case 'learning_style':
                    endpoint = '/api/learning/submit-quiz';
                    payload = { responses: this.responses };
                    break;
                case 'personality':
                    endpoint = '/api/personality/submit-personality';
                    payload = { responses: this.responses };
                    break;
                default:
                    throw new Error('نوع الاختبار غير معروف');
            }

            const result = await Mueen.apiRequest(endpoint, {
                method: 'POST',
                body: JSON.stringify(payload)
            });

            Mueen.showAlert(result.message || 'تم تقديم الاختبار بنجاح', 'success');
            
            // Redirect based on quiz type
            setTimeout(() => {
                if (this.quizType === 'learning_style') {
                    window.location.href = '/dashboard';
                } else {
                    window.location.href = '/interests-assessment';
                }
            }, 2000);

        } catch (error) {
            console.error('Error submitting quiz:', error);
            Mueen.showAlert(error.message || 'حدث خطأ في تقديم الاختبار', 'danger');
        } finally {
            this.isSubmitting = false;
            const submitBtn = document.getElementById('submitBtn');
            if (submitBtn) {
                submitBtn.disabled = false;
                submitBtn.innerHTML = '<i class="fas fa-paper-plane me-2"></i>تقديم الاختبار';
            }
        }
    }

    getProgressPercentage() {
        return Math.round((Object.keys(this.responses).length / this.questions.length) * 100);
    }
}

// Interests Assessment Manager
class InterestsManager {
    constructor() {
        this.interestsText = '';
        this.isSubmitting = false;
    }

    setupEventListeners() {
        const interestsTextarea = document.getElementById('interestsText');
        const submitBtn = document.getElementById('submitInterestsBtn');

        if (interestsTextarea) {
            interestsTextarea.addEventListener('input', (e) => {
                this.interestsText = e.target.value;
                this.updateSubmitButton();
            });
        }

        if (submitBtn) {
            submitBtn.addEventListener('click', () => this.submitInterests());
        }
    }

    updateSubmitButton() {
        const submitBtn = document.getElementById('submitInterestsBtn');
        if (submitBtn) {
            submitBtn.disabled = this.interestsText.trim().length < 10;
        }
    }

    async submitInterests() {
        if (this.isSubmitting || this.interestsText.trim().length < 10) return;
        
        this.isSubmitting = true;
        
        try {
            const submitBtn = document.getElementById('submitInterestsBtn');
            if (submitBtn) {
                submitBtn.disabled = true;
                submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>جاري التحليل...';
            }

            const result = await Mueen.apiRequest('/api/personality/submit-interests', {
                method: 'POST',
                body: JSON.stringify({ interests: this.interestsText })
            });

            Mueen.showAlert(result.message || 'تم تحليل اهتماماتك بنجاح', 'success');
            
            setTimeout(() => {
                window.location.href = '/career-recommendations';
            }, 2000);

        } catch (error) {
            console.error('Error submitting interests:', error);
            Mueen.showAlert(error.message || 'حدث خطأ في تحليل الاهتمامات', 'danger');
        } finally {
            this.isSubmitting = false;
            const submitBtn = document.getElementById('submitInterestsBtn');
            if (submitBtn) {
                submitBtn.disabled = false;
                submitBtn.innerHTML = '<i class="fas fa-paper-plane me-2"></i>تحليل الاهتمامات';
            }
        }
    }
}

// Global quiz instances
window.learningStyleQuiz = null;
window.personalityQuiz = null;
window.interestsManager = null;

// Initialize quiz based on page
document.addEventListener('DOMContentLoaded', function() {
    const path = window.location.pathname;
    
    if (path.includes('learning-quiz')) {
        window.learningStyleQuiz = new QuizManager('learning_style');
        initializeLearningStyleQuiz();
    } else if (path.includes('personality-test')) {
        window.personalityQuiz = new QuizManager('personality');
        initializePersonalityQuiz();
    } else if (path.includes('interests-assessment')) {
        window.interestsManager = new InterestsManager();
        window.interestsManager.setupEventListeners();
    }
});

async function initializeLearningStyleQuiz() {
    const questions = await window.learningStyleQuiz.loadQuestions();
    if (questions.length > 0) {
        window.learningStyleQuiz.displayQuestion();
    }
}

async function initializePersonalityQuiz() {
    const questions = await window.personalityQuiz.loadQuestions();
    if (questions.length > 0) {
        window.personalityQuiz.displayQuestion();
    }
}