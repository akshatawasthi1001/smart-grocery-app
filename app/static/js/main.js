// Enhanced JavaScript for Smart Grocery App v3.0
// Global utilities and shared functionality

// Global configuration
const CONFIG = {
    API_BASE_URL: '',
    ANIMATION_DURATION: 300,
    NOTIFICATION_TIMEOUT: 5000,
    MAX_RETRIES: 3
};

// Utility functions
const Utils = {
    // Show success/error messages
    showMessage(message, type = 'success') {
        const messageDiv = document.createElement('div');
        messageDiv.className = `fixed top-4 right-4 px-6 py-3 rounded-lg shadow-lg z-50 transition-all duration-300 transform translate-x-full ${
            type === 'success' ? 'bg-green-600 text-white' : 
            type === 'error' ? 'bg-red-600 text-white' : 
            'bg-blue-600 text-white'
        }`;
        messageDiv.innerHTML = `
            <div class="flex items-center space-x-2">
                <svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    ${type === 'success' ? 
                        '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path>' :
                        type === 'error' ?
                        '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>' :
                        '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>'
                    }
                </svg>
                <span>${message}</span>
            </div>
        `;

        document.body.appendChild(messageDiv);

        // Animate in
        setTimeout(() => {
            messageDiv.classList.remove('translate-x-full');
        }, 10);

        // Animate out and remove
        setTimeout(() => {
            messageDiv.classList.add('translate-x-full');
            setTimeout(() => {
                messageDiv.remove();
            }, CONFIG.ANIMATION_DURATION);
        }, CONFIG.NOTIFICATION_TIMEOUT);
    },

    // Format dates
    formatDate(dateString, options = {}) {
        if (!dateString) return '';
        const date = new Date(dateString);
        const defaultOptions = { year: 'numeric', month: 'short', day: 'numeric' };
        return date.toLocaleDateString('en-US', { ...defaultOptions, ...options });
    },

    // Format currency
    formatCurrency(amount) {
        return new Intl.NumberFormat('en-US', {
            style: 'currency',
            currency: 'USD'
        }).format(amount || 0);
    },

    // Check if date is soon or expired
    getDateStatus(dateString, warningDays = 3) {
        if (!dateString) return null;

        const date = new Date(dateString);
        const now = new Date();
        const diffTime = date - now;
        const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));

        if (diffDays < 0) return 'expired';
        if (diffDays <= warningDays) return 'expiring-soon';
        return 'normal';
    },

    // Debounce function
    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }
};

// Enhanced API wrapper with error handling and retries
const API = {
    async request(url, options = {}) {
        const defaultOptions = {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            }
        };

        let lastError;
        for (let attempt = 0; attempt < CONFIG.MAX_RETRIES; attempt++) {
            try {
                const response = await fetch(url, { ...defaultOptions, ...options });

                if (!response.ok) {
                    const errorData = await response.json().catch(() => ({ error: 'Unknown error' }));
                    throw new Error(errorData.error || `HTTP ${response.status}: ${response.statusText}`);
                }

                return await response.json();
            } catch (error) {
                lastError = error;
                console.warn(`API request attempt ${attempt + 1} failed:`, error);

                // Don't retry on client errors (4xx)
                if (error.message.includes('4')) {
                    break;
                }

                // Wait before retrying
                if (attempt < CONFIG.MAX_RETRIES - 1) {
                    await new Promise(resolve => setTimeout(resolve, Math.pow(2, attempt) * 1000));
                }
            }
        }

        throw lastError;
    },

    // Convenience methods
    get(url) {
        return this.request(url);
    },

    post(url, data) {
        return this.request(url, {
            method: 'POST',
            body: JSON.stringify(data)
        });
    },

    put(url, data) {
        return this.request(url, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
    },

    delete(url) {
        return this.request(url, {
            method: 'DELETE'
        });
    }
};

// Loading state management
const LoadingManager = {
    show(element) {
        if (element) {
            element.classList.add('loading');
            element.style.pointerEvents = 'none';

            // Add spinner if it doesn't exist
            if (!element.querySelector('.spinner')) {
                const spinner = document.createElement('div');
                spinner.className = 'spinner absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2';
                element.style.position = 'relative';
                element.appendChild(spinner);
            }
        }
    },

    hide(element) {
        if (element) {
            element.classList.remove('loading');
            element.style.pointerEvents = 'auto';

            const spinner = element.querySelector('.spinner');
            if (spinner) {
                spinner.remove();
            }
        }
    }
};

// Form validation utilities
const FormValidator = {
    validateEmail(email) {
        const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return re.test(email);
    },

    validateRequired(value) {
        return value != null && value.trim() !== '';
    },

    validateNumber(value, min = null, max = null) {
        const num = parseFloat(value);
        if (isNaN(num)) return false;
        if (min !== null && num < min) return false;
        if (max !== null && num > max) return false;
        return true;
    },

    validateDate(dateString) {
        const date = new Date(dateString);
        return !isNaN(date.getTime());
    },

    showFieldError(fieldElement, message) {
        // Remove existing error
        const existingError = fieldElement.parentElement.querySelector('.field-error');
        if (existingError) {
            existingError.remove();
        }

        // Add error styling
        fieldElement.classList.add('border-red-500', 'border-2');

        // Add error message
        const errorDiv = document.createElement('div');
        errorDiv.className = 'field-error text-red-500 text-sm mt-1';
        errorDiv.textContent = message;
        fieldElement.parentElement.appendChild(errorDiv);
    },

    clearFieldError(fieldElement) {
        fieldElement.classList.remove('border-red-500', 'border-2');
        const existingError = fieldElement.parentElement.querySelector('.field-error');
        if (existingError) {
            existingError.remove();
        }
    }
};

// Local storage utilities
const Storage = {
    set(key, value) {
        try {
            localStorage.setItem(`smart-grocery-${key}`, JSON.stringify(value));
        } catch (error) {
            console.warn('Could not save to localStorage:', error);
        }
    },

    get(key) {
        try {
            const item = localStorage.getItem(`smart-grocery-${key}`);
            return item ? JSON.parse(item) : null;
        } catch (error) {
            console.warn('Could not read from localStorage:', error);
            return null;
        }
    },

    remove(key) {
        try {
            localStorage.removeItem(`smart-grocery-${key}`);
        } catch (error) {
            console.warn('Could not remove from localStorage:', error);
        }
    }
};

// Initialize page
document.addEventListener('DOMContentLoaded', function() {
    // Add fade-in animation to main content
    const main = document.querySelector('main');
    if (main) {
        main.classList.add('fade-in');
    }

    // Initialize tooltips
    initializeTooltips();

    // Initialize form enhancements
    initializeFormEnhancements();

    // Initialize keyboard shortcuts
    initializeKeyboardShortcuts();

    // Initialize responsive features
    initializeResponsiveFeatures();
});

function initializeTooltips() {
    // Simple tooltip implementation
    const tooltipElements = document.querySelectorAll('[data-tooltip]');
    tooltipElements.forEach(element => {
        element.addEventListener('mouseenter', showTooltip);
        element.addEventListener('mouseleave', hideTooltip);
    });
}

function showTooltip(event) {
    const element = event.target;
    const text = element.getAttribute('data-tooltip');

    const tooltip = document.createElement('div');
    tooltip.className = 'absolute z-50 px-2 py-1 text-sm text-white bg-gray-800 rounded shadow-lg tooltip';
    tooltip.textContent = text;

    document.body.appendChild(tooltip);

    const rect = element.getBoundingClientRect();
    tooltip.style.left = rect.left + rect.width / 2 - tooltip.offsetWidth / 2 + 'px';
    tooltip.style.top = rect.top - tooltip.offsetHeight - 5 + 'px';
}

function hideTooltip() {
    const tooltip = document.querySelector('.tooltip');
    if (tooltip) {
        tooltip.remove();
    }
}

function initializeFormEnhancements() {
    // Add floating labels and validation
    const inputs = document.querySelectorAll('input, textarea, select');
    inputs.forEach(input => {
        // Clear validation errors on input
        input.addEventListener('input', () => {
            FormValidator.clearFieldError(input);
        });

        // Add focus/blur effects
        input.addEventListener('focus', () => {
            input.classList.add('ring-2', 'ring-primary-500');
        });

        input.addEventListener('blur', () => {
            input.classList.remove('ring-2', 'ring-primary-500');
        });
    });
}

function initializeKeyboardShortcuts() {
    document.addEventListener('keydown', function(e) {
        // Escape key to close modals and panels
        if (e.key === 'Escape') {
            const modals = document.querySelectorAll('.fixed.inset-0:not(.hidden)');
            modals.forEach(modal => {
                modal.classList.add('hidden');
            });

            const panels = document.querySelectorAll('.notification-panel:not(.hidden)');
            panels.forEach(panel => {
                panel.classList.add('hidden');
            });
        }

        // Ctrl/Cmd + S to save (prevent default and trigger save)
        if ((e.ctrlKey || e.metaKey) && e.key === 's') {
            e.preventDefault();
            const saveButton = document.querySelector('[data-save-button]');
            if (saveButton && !saveButton.disabled) {
                saveButton.click();
            }
        }

        // Ctrl/Cmd + N for new item
        if ((e.ctrlKey || e.metaKey) && e.key === 'n') {
            e.preventDefault();
            const addButton = document.querySelector('[data-add-button]');
            if (addButton) {
                addButton.click();
            }
        }
    });
}

function initializeResponsiveFeatures() {
    // Handle mobile navigation
    const mobileMenuButton = document.getElementById('mobile-menu-button');
    const mobileMenu = document.getElementById('mobile-menu');

    if (mobileMenuButton && mobileMenu) {
        mobileMenuButton.addEventListener('click', () => {
            mobileMenu.classList.toggle('hidden');
        });
    }

    // Handle window resize
    let resizeTimer;
    window.addEventListener('resize', () => {
        clearTimeout(resizeTimer);
        resizeTimer = setTimeout(() => {
            // Refresh charts if they exist
            if (window.refreshCharts) {
                window.refreshCharts();
            }
        }, 250);
    });
}

// Export utilities for use in other scripts
window.Utils = Utils;
window.API = API;
window.LoadingManager = LoadingManager;
window.FormValidator = FormValidator;
window.Storage = Storage;
