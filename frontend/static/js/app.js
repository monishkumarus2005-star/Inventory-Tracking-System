/**
 * Inventory Tracking System - Main JavaScript File
 * Handles frontend interactions, AJAX requests, and UI updates
 */

// Global variables
let currentUser = null;
let alertsInterval = null;

// DOM Content Loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

/**
 * Initialize the application
 */
function initializeApp() {
    // Load current user info
    loadCurrentUser();
    
    // Initialize tooltips and popovers
    initializeTooltips();
    
    // Setup form validation
    setupFormValidation();
    
    // Setup AJAX CSRF token
    setupCSRFToken();
    
    // Start real-time alerts polling
    startAlertsPolling();
    
    // Setup navigation
    setupNavigation();
    
    // Setup modals
    setupModals();
    
    // Setup data tables
    setupDataTables();
}

/**
 * Load current user information
 */
async function loadCurrentUser() {
    try {
        const response = await fetch('/auth/api/current-user');
        if (response.ok) {
            const data = await response.json();
            currentUser = data.user;
            updateUserUI();
        }
    } catch (error) {
        console.error('Error loading user:', error);
    }
}

/**
 * Update UI with current user information
 */
function updateUserUI() {
    if (currentUser) {
        // Update user menu
        const userMenu = document.querySelector('.user-menu');
        if (userMenu) {
            userMenu.innerHTML = `
                <span class="text-secondary">Welcome, ${currentUser.first_name}</span>
                <div class="dropdown">
                    <button class="btn btn-outline-primary btn-sm dropdown-toggle" type="button" data-toggle="dropdown">
                        <i class="fas fa-user"></i> ${currentUser.username}
                    </button>
                    <div class="dropdown-menu">
                        <a class="dropdown-item" href="/auth/profile">
                            <i class="fas fa-user-circle"></i> Profile
                        </a>
                        ${currentUser.role === 'Admin' ? `
                            <a class="dropdown-item" href="/auth/users">
                                <i class="fas fa-users"></i> Manage Users
                            </a>
                        ` : ''}
                        <div class="dropdown-divider"></div>
                        <a class="dropdown-item" href="/auth/logout">
                            <i class="fas fa-sign-out-alt"></i> Logout
                        </a>
                    </div>
                </div>
            `;
        }
        
        // Show/hide admin-only elements
        const adminElements = document.querySelectorAll('.admin-only');
        adminElements.forEach(element => {
            element.style.display = currentUser.role === 'Admin' ? 'block' : 'none';
        });
    }
}

/**
 * Initialize tooltips
 */
function initializeTooltips() {
    const tooltipElements = document.querySelectorAll('[data-tooltip]');
    tooltipElements.forEach(element => {
        element.addEventListener('mouseenter', function() {
            const tooltip = document.createElement('div');
            tooltip.className = 'tooltip';
            tooltip.textContent = this.getAttribute('data-tooltip');
            document.body.appendChild(tooltip);
            
            const rect = this.getBoundingClientRect();
            tooltip.style.left = rect.left + (rect.width / 2) - (tooltip.offsetWidth / 2) + 'px';
            tooltip.style.top = rect.top - tooltip.offsetHeight - 5 + 'px';
        });
        
        element.addEventListener('mouseleave', function() {
            const tooltip = document.querySelector('.tooltip');
            if (tooltip) {
                tooltip.remove();
            }
        });
    });
}

/**
 * Setup form validation
 */
function setupFormValidation() {
    const forms = document.querySelectorAll('form[data-validate]');
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            if (!validateForm(this)) {
                e.preventDefault();
            }
        });
    });
}

/**
 * Validate form fields
 */
function validateForm(form) {
    let isValid = true;
    const requiredFields = form.querySelectorAll('[required]');
    
    requiredFields.forEach(field => {
        if (!field.value.trim()) {
            showFieldError(field, 'This field is required');
            isValid = false;
        } else {
            clearFieldError(field);
        }
        
        // Email validation
        if (field.type === 'email' && field.value) {
            const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            if (!emailRegex.test(field.value)) {
                showFieldError(field, 'Please enter a valid email address');
                isValid = false;
            }
        }
        
        // Number validation
        if (field.type === 'number' && field.value) {
            const num = parseFloat(field.value);
            const min = parseFloat(field.getAttribute('min'));
            const max = parseFloat(field.getAttribute('max'));
            
            if (!isNaN(min) && num < min) {
                showFieldError(field, `Minimum value is ${min}`);
                isValid = false;
            }
            
            if (!isNaN(max) && num > max) {
                showFieldError(field, `Maximum value is ${max}`);
                isValid = false;
            }
        }
    });
    
    return isValid;
}

/**
 * Show field error
 */
function showFieldError(field, message) {
    clearFieldError(field);
    
    field.classList.add('is-invalid');
    
    const errorElement = document.createElement('div');
    errorElement.className = 'invalid-feedback';
    errorElement.textContent = message;
    
    field.parentNode.appendChild(errorElement);
}

/**
 * Clear field error
 */
function clearFieldError(field) {
    field.classList.remove('is-invalid');
    const errorElement = field.parentNode.querySelector('.invalid-feedback');
    if (errorElement) {
        errorElement.remove();
    }
}

/**
 * Setup CSRF token for AJAX requests
 */
function setupCSRFToken() {
    // Get CSRF token from meta tag
    const csrfToken = document.querySelector('meta[name="csrf-token"]');
    if (csrfToken) {
        // Setup AJAX headers
        const originalFetch = window.fetch;
        window.fetch = function(...args) {
            const [url, options = {}] = args;
            
            if (options.method && ['POST', 'PUT', 'DELETE', 'PATCH'].includes(options.method.toUpperCase())) {
                options.headers = {
                    ...options.headers,
                    'X-CSRFToken': csrfToken.getAttribute('content')
                };
            }
            
            return originalFetch.apply(this, args);
        };
    }
}

/**
 * Start real-time alerts polling
 */
function startAlertsPolling() {
    // Update alerts every 30 seconds
    alertsInterval = setInterval(updateAlertsCount, 30000);
    updateAlertsCount();
}

/**
 * Update alerts count
 */
async function updateAlertsCount() {
    try {
        const response = await fetch('/alerts/api/alerts/unread-count');
        if (response.ok) {
            const data = await response.json();
            updateAlertsBadge(data.unread_count);
        }
    } catch (error) {
        console.error('Error updating alerts:', error);
    }
}

/**
 * Update alerts badge
 */
function updateAlertsBadge(count) {
    const alertsBadge = document.querySelector('.alerts-badge');
    if (alertsBadge) {
        if (count > 0) {
            alertsBadge.textContent = count;
            alertsBadge.style.display = 'inline-block';
        } else {
            alertsBadge.style.display = 'none';
        }
    }
}

/**
 * Setup navigation
 */
function setupNavigation() {
    // Handle mobile menu toggle
    const menuToggle = document.querySelector('.menu-toggle');
    const sidebar = document.querySelector('.sidebar');
    
    if (menuToggle && sidebar) {
        menuToggle.addEventListener('click', function() {
            sidebar.classList.toggle('show');
        });
    }
    
    // Handle active navigation state
    const currentPath = window.location.pathname;
    const navLinks = document.querySelectorAll('.nav-menu a, .sidebar-menu a');
    
    navLinks.forEach(link => {
        if (link.getAttribute('href') === currentPath) {
            link.classList.add('active');
        }
    });
}

/**
 * Setup modals
 */
function setupModals() {
    // Handle modal close buttons
    const closeButtons = document.querySelectorAll('.modal-close');
    closeButtons.forEach(button => {
        button.addEventListener('click', function() {
            const modal = this.closest('.modal');
            if (modal) {
                modal.classList.remove('show');
            }
        });
    });
    
    // Close modal on outside click
    const modals = document.querySelectorAll('.modal');
    modals.forEach(modal => {
        modal.addEventListener('click', function(e) {
            if (e.target === this) {
                this.classList.remove('show');
            }
        });
    });
}

/**
 * Setup data tables
 */
function setupDataTables() {
    const tables = document.querySelectorAll('.data-table');
    tables.forEach(table => {
        setupDataTable(table);
    });
}

/**
 * Setup individual data table
 */
function setupDataTable(table) {
    const searchInput = table.querySelector('.table-search');
    const pagination = table.querySelector('.pagination');
    
    if (searchInput) {
        searchInput.addEventListener('input', function() {
            filterTable(table, this.value);
        });
    }
    
    if (pagination) {
        setupPagination(table, pagination);
    }
}

/**
 * Filter table rows
 */
function filterTable(table, searchTerm) {
    const rows = table.querySelectorAll('tbody tr');
    const term = searchTerm.toLowerCase();
    
    rows.forEach(row => {
        const text = row.textContent.toLowerCase();
        row.style.display = text.includes(term) ? '' : 'none';
    });
}

/**
 * Setup pagination
 */
function setupPagination(table, pagination) {
    const links = pagination.querySelectorAll('a');
    links.forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const page = this.getAttribute('data-page');
            if (page) {
                loadTablePage(table, page);
            }
        });
    });
}

/**
 * Load table page via AJAX
 */
async function loadTablePage(table, page) {
    const url = table.getAttribute('data-url');
    if (!url) return;
    
    try {
        const response = await fetch(`${url}?page=${page}`);
        if (response.ok) {
            const html = await response.text();
            const tbody = table.querySelector('tbody');
            if (tbody) {
                tbody.innerHTML = html;
            }
        }
    } catch (error) {
        console.error('Error loading table page:', error);
    }
}

/**
 * Show modal
 */
function showModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.add('show');
    }
}

/**
 * Hide modal
 */
function hideModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.remove('show');
    }
}

/**
 * Show loading spinner
 */
function showLoading(element) {
    if (!element) return;
    
    const spinner = document.createElement('div');
    spinner.className = 'spinner-container';
    spinner.innerHTML = '<div class="spinner"></div>';
    
    element.style.position = 'relative';
    element.appendChild(spinner);
}

/**
 * Hide loading spinner
 */
function hideLoading(element) {
    if (!element) return;
    
    const spinner = element.querySelector('.spinner-container');
    if (spinner) {
        spinner.remove();
    }
}

/**
 * Show alert message
 */
function showAlert(message, type = 'info') {
    const alert = document.createElement('div');
    alert.className = `alert alert-${type} alert-dismissible`;
    alert.innerHTML = `
        ${message}
        <button type="button" class="alert-close" onclick="this.parentElement.remove()">
            <i class="fas fa-times"></i>
        </button>
    `;
    
    const container = document.querySelector('.container');
    if (container) {
        container.insertBefore(alert, container.firstChild);
    }
    
    // Auto-hide after 5 seconds
    setTimeout(() => {
        if (alert.parentElement) {
            alert.remove();
        }
    }, 5000);
}

/**
 * Format date
 */
function formatDate(dateString) {
    if (!dateString) return '';
    
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
    });
}

/**
 * Format currency
 */
function formatCurrency(amount) {
    if (!amount) return '$0.00';
    
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD'
    }).format(amount);
}

/**
 * Format number
 */
function formatNumber(number) {
    if (!number) return '0';
    
    return new Intl.NumberFormat('en-US').format(number);
}

/**
 * Debounce function
 */
function debounce(func, wait) {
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

/**
 * Confirm action
 */
function confirmAction(message, callback) {
    if (confirm(message)) {
        callback();
    }
}

/**
 * Export data to CSV
 */
function exportToCSV(data, filename) {
    const csv = convertToCSV(data);
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.setAttribute('hidden', '');
    a.setAttribute('href', url);
    a.setAttribute('download', filename);
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
}

/**
 * Convert data to CSV
 */
function convertToCSV(data) {
    if (!data || data.length === 0) return '';
    
    const headers = Object.keys(data[0]);
    const csvHeaders = headers.join(',');
    
    const csvRows = data.map(row => {
        return headers.map(header => {
            const value = row[header];
            return typeof value === 'string' ? `"${value}"` : value;
        }).join(',');
    });
    
    return [csvHeaders, ...csvRows].join('\n');
}

/**
 * Print element
 */
function printElement(elementId) {
    const element = document.getElementById(elementId);
    if (!element) return;
    
    const printWindow = window.open('', '_blank');
    printWindow.document.write(`
        <html>
            <head>
                <title>Print</title>
                <style>
                    body { font-family: Arial, sans-serif; }
                    table { width: 100%; border-collapse: collapse; }
                    th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
                    th { background-color: #f2f2f2; }
                </style>
            </head>
            <body>
                ${element.innerHTML}
            </body>
        </html>
    `);
    printWindow.document.close();
    printWindow.print();
}

// Cleanup on page unload
window.addEventListener('beforeunload', function() {
    if (alertsInterval) {
        clearInterval(alertsInterval);
    }
});
