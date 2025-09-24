// Main JavaScript for Mueen Platform

// Global variables
let currentUser = null;
let accessToken = localStorage.getItem('access_token');

// Initialize app
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

function initializeApp() {
    // Set up API defaults
    setupAPIDefaults();

    // Check authentication status
    checkAuthStatus();

    // Initialize tooltips and popovers
    initializeBootstrapComponents();

    // Set up global event listeners
    setupEventListeners();
}

function setupAPIDefaults() {
    // Add authorization header to all requests if token exists
    if (accessToken) {
        axios.defaults.headers.common['Authorization'] = `Bearer ${accessToken}`;
    }
}

function checkAuthStatus() {
    const token = localStorage.getItem('access_token');
    if (token && !isTokenExpired(token)) {
        // Token exists and is valid
        setupAuthenticatedUI();
    } else {
        // No token or expired
        localStorage.removeItem('access_token');
        setupUnauthenticatedUI();
    }
}

function isTokenExpired(token) {
    try {
        const payload = JSON.parse(atob(token.split('.')[1]));
        return payload.exp * 1000 < Date.now();
    } catch (e) {
        return true;
    }
}

function setupAuthenticatedUI() {
    // Update UI for authenticated user
    const authElements = document.querySelectorAll('[data-auth="required"]');
    authElements.forEach(el => el.style.display = 'block');

    const guestElements = document.querySelectorAll('[data-auth="guest"]');
    guestElements.forEach(el => el.style.display = 'none');
}

function setupUnauthenticatedUI() {
    // Update UI for guest user
    const authElements = document.querySelectorAll('[data-auth="required"]');
    authElements.forEach(el => el.style.display = 'none');

    const guestElements = document.querySelectorAll('[data-auth="guest"]');
    guestElements.forEach(el => el.style.display = 'block');
}

function initializeBootstrapComponents() {
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Initialize popovers
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });
}

function setupEventListeners() {
    // Logout functionality
    document.addEventListener('click', function(e) {
        if (e.target.matches('[data-action="logout"]')) {
            e.preventDefault();
            logout();
        }
    });
}

// Authentication functions
async function logout() {
    try {
        // Call logout API
        await fetch('/api/auth/logout', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${accessToken}`
            }
        });
    } catch (error) {
        console.error('Logout error:', error);
    } finally {
        // Clear local storage and redirect
        localStorage.removeItem('access_token');
        sessionStorage.clear();
        window.location.href = '/';
    }
}

// API helper functions
async function apiRequest(url, options = {}) {
    const defaultOptions = {
        headers: {
            'Content-Type': 'application/json',
        }
    };

    if (accessToken) {
        defaultOptions.headers['Authorization'] = `Bearer ${accessToken}`;
    }

    const finalOptions = {
        ...defaultOptions,
        ...options,
        headers: {
            ...defaultOptions.headers,
            ...options.headers
        }
    };

    try {
        const response = await fetch(url, finalOptions);
        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || 'حدث خطأ في الخادم');
        }

        return data;
    } catch (error) {
        console.error('API Request Error:', error);
        throw error;
    }
}

// UI helper functions
function showAlert(message, type = 'info', containerId = 'alert-container') {
    const container = document.getElementById(containerId);
    if (!container) return;

    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;

    container.appendChild(alertDiv);

    // Auto dismiss after 5 seconds
    setTimeout(() => {
        if (alertDiv.parentNode) {
            alertDiv.remove();
        }
    }, 5000);
}

function showLoading(elementId, show = true) {
    const element = document.getElementById(elementId);
    if (!element) return;

    if (show) {
        element.innerHTML = `
            <div class="text-center">
                <div class="spinner-border text-primary" role="status">
                    <span class="visually-hidden">جاري التحميل...</span>
                </div>
                <p class="mt-2">جاري التحميل...</p>
            </div>
        `;
    }
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('ar-EG', {
        year: 'numeric',
        month: 'long',
        day: 'numeric'
    });
}

function formatPercentage(value) {
    return Math.round(value) + '%';
}

// Animation helpers
function fadeInElement(element, duration = 500) {
    element.style.opacity = '0';
    element.style.display = 'block';

    let start = null;
    function animate(timestamp) {
        if (!start) start = timestamp;
        const progress = timestamp - start;

        element.style.opacity = Math.min(progress / duration, 1);

        if (progress < duration) {
            requestAnimationFrame(animate);
        }
    }

    requestAnimationFrame(animate);
}

function slideInElement(element, direction = 'up', duration = 500) {
    const translateStart = direction === 'up' ? '30px' : '-30px';

    element.style.transform = `translateY(${translateStart})`;
    element.style.opacity = '0';
    element.style.display = 'block';

    setTimeout(() => {
        element.style.transition = `all ${duration}ms ease`;
        element.style.transform = 'translateY(0)';
        element.style.opacity = '1';
    }, 10);
}

// Form validation helpers
function validateEmail(email) {
    const re = /^[^\s@]+@[^\s@]+.[^\s@]+$/;
    return re.test(email);
}

function validatePassword(password) {
    return password.length >= 6;
}

function validateForm(formId, rules) {
    const form = document.getElementById(formId);
    if (!form) return false;

    let isValid = true;
    const errors = [];

    for (const [fieldName, rule] of Object.entries(rules)) {
        const field = form.querySelector(`[name="${fieldName}"]`);
        if (!field) continue;

        const value = field.value.trim();

        if (rule.required && !value) {
            errors.push(`حقل ${rule.label || fieldName} مطلوب`);
            isValid = false;
            field.classList.add('is-invalid');
        } else if (value && rule.validate && !rule.validate(value)) {
            errors.push(rule.message || `حقل ${rule.label || fieldName} غير صحيح`);
            isValid = false;
            field.classList.add('is-invalid');
        } else {
            field.classList.remove('is-invalid');
            field.classList.add('is-valid');
        }
    }

    if (!isValid) {
        showAlert(errors.join('<br>'), 'danger');
    }

    return isValid;
}

// Data persistence helpers
function saveToLocalStorage(key, data) {
    try {
        localStorage.setItem(key, JSON.stringify(data));
    } catch (error) {
        console.error('Error saving to localStorage:', error);
    }
}

function getFromLocalStorage(key, defaultValue = null) {
    try {
        const data = localStorage.getItem(key);
        return data ? JSON.parse(data) : defaultValue;
    } catch (error) {
        console.error('Error reading from localStorage:', error);
        return defaultValue;
    }
}

// Progress tracking
function updateProgress(current, total, containerId) {
    const container = document.getElementById(containerId);
    if (!container) return;

    const percentage = Math.round((current / total) * 100);

    container.innerHTML = `
        <div class="progress mb-3">
            <div class="progress-bar bg-primary" role="progressbar" 
                 style="width: ${percentage}%" 
                 aria-valuenow="${percentage}" 
                 aria-valuemin="0" 
                 aria-valuemax="100">
                ${percentage}%
            </div>
        </div>
        <p class="text-muted text-center">السؤال ${current} من ${total}</p>
    `;
}

// Quiz helpers
function shuffleArray(array) {
    const shuffled = [...array];
    for (let i = shuffled.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]];
    }
    return shuffled;
}

function calculateScore(responses, scoringRules) {
    const scores = {};

    for (const [questionId, response] of Object.entries(responses)) {
        const rule = scoringRules[questionId];
        if (!rule) continue;

        for (const [category, points] of Object.entries(rule)) {
            if (!scores[category]) scores[category] = 0;

            if (response === category || 
                (Array.isArray(response) && response.includes(category))) {
                scores[category] += points;
            }
        }
    }

    return scores;
}

// Export global functions
window.Mueen = {
    apiRequest,
    showAlert,
    showLoading,
    formatDate,
    formatPercentage,
    validateForm,
    saveToLocalStorage,
    getFromLocalStorage,
    updateProgress,
    logout
};