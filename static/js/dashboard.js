// Dashboard JavaScript functionality for recruitment system

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Initialize popovers
    var popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    var popoverList = popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });

    // Auto-dismiss alerts after 5 seconds
    setTimeout(function() {
        var alerts = document.querySelectorAll('.alert');
        alerts.forEach(function(alert) {
            var alertInstance = new bootstrap.Alert(alert);
            alertInstance.close();
        });
    }, 5000);

    // Search form auto-submit on filter change
    var filterForm = document.querySelector('form[method="get"]');
    if (filterForm) {
        var selectElements = filterForm.querySelectorAll('select');
        selectElements.forEach(function(select) {
            select.addEventListener('change', function() {
                filterForm.submit();
            });
        });
    }

    // Smooth scrolling for anchor links
    var anchorLinks = document.querySelectorAll('a[href^="#"]');
    anchorLinks.forEach(function(link) {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            var target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });

    // Candidate card hover effects
    var candidateCards = document.querySelectorAll('.candidate-card');
    candidateCards.forEach(function(card) {
        card.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-5px)';
            this.style.boxShadow = '0 8px 25px rgba(0, 0, 0, 0.15)';
        });

        card.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
            this.style.boxShadow = '0 2px 10px rgba(0, 0, 0, 0.1)';
        });
    });

    // Loading states for buttons
    var submitButtons = document.querySelectorAll('button[type="submit"]');
    submitButtons.forEach(function(button) {
        button.addEventListener('click', function() {
            var form = this.closest('form');
            if (form && form.checkValidity()) {
                this.disabled = true;
                var originalText = this.innerHTML;
                this.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span>Processing...';
                
                // Re-enable after 10 seconds as fallback
                setTimeout(() => {
                    this.disabled = false;
                    this.innerHTML = originalText;
                }, 10000);
            }
        });
    });
});

// Global utility functions
window.RecruitmentDashboard = {
    // Show success message
    showSuccess: function(message) {
        this.showAlert(message, 'success');
    },

    // Show error message
    showError: function(message) {
        this.showAlert(message, 'danger');
    },

    // Show info message
    showInfo: function(message) {
        this.showAlert(message, 'info');
    },

    // Show warning message
    showWarning: function(message) {
        this.showAlert(message, 'warning');
    },

    // Generic alert function
    showAlert: function(message, type) {
        var alertHTML = `
            <div class="alert alert-${type} alert-dismissible fade show" role="alert">
                ${message}
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            </div>
        `;
        
        var container = document.querySelector('.container-fluid');
        if (container) {
            var alertDiv = document.createElement('div');
            alertDiv.innerHTML = alertHTML;
            container.insertBefore(alertDiv.firstElementChild, container.firstElementChild);
            
            // Auto-dismiss after 5 seconds
            setTimeout(function() {
                var alert = container.querySelector('.alert');
                if (alert) {
                    var alertInstance = new bootstrap.Alert(alert);
                    alertInstance.close();
                }
            }, 5000);
        }
    },

    // Format phone number for display
    formatPhone: function(phone) {
        if (!phone) return '';
        
        // Remove all non-digit characters
        var cleaned = phone.replace(/\D/g, '');
        
        // UAE format
        if (cleaned.startsWith('971')) {
            return '+971 ' + cleaned.substring(3, 5) + ' ' + cleaned.substring(5, 8) + ' ' + cleaned.substring(8);
        }
        
        // US format
        if (cleaned.length === 10) {
            return '(' + cleaned.substring(0, 3) + ') ' + cleaned.substring(3, 6) + '-' + cleaned.substring(6);
        }
        
        return phone; // Return original if no format matches
    },

    // Copy text to clipboard
    copyToClipboard: function(text) {
        if (navigator.clipboard) {
            navigator.clipboard.writeText(text).then(() => {
                this.showSuccess('Copied to clipboard!');
            }).catch(() => {
                this.fallbackCopyTextToClipboard(text);
            });
        } else {
            this.fallbackCopyTextToClipboard(text);
        }
    },

    // Fallback copy function
    fallbackCopyTextToClipboard: function(text) {
        var textArea = document.createElement("textarea");
        textArea.value = text;
        textArea.style.top = "0";
        textArea.style.left = "0";
        textArea.style.position = "fixed";
        
        document.body.appendChild(textArea);
        textArea.focus();
        textArea.select();
        
        try {
            document.execCommand('copy');
            this.showSuccess('Copied to clipboard!');
        } catch (err) {
            this.showError('Failed to copy to clipboard');
        }
        
        document.body.removeChild(textArea);
    },

    // Get CSRF token
    getCSRFToken: function() {
        var token = document.querySelector('[name=csrfmiddlewaretoken]');
        return token ? token.value : '';
    },

    // Make AJAX request with CSRF token
    ajaxRequest: function(url, options = {}) {
        var defaultOptions = {
            headers: {
                'X-CSRFToken': this.getCSRFToken(),
                'Content-Type': 'application/json'
            }
        };
        
        var mergedOptions = Object.assign(defaultOptions, options);
        
        return fetch(url, mergedOptions);
    },

    // Debounce function for search
    debounce: function(func, wait) {
        var timeout;
        return function executedFunction(...args) {
            var later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    },

    // Initialize search with debounce
    initializeSearch: function() {
        var searchInput = document.querySelector('input[name="search"]');
        if (searchInput) {
            var debouncedSearch = this.debounce(function() {
                searchInput.closest('form').submit();
            }, 500);
            
            searchInput.addEventListener('input', debouncedSearch);
        }
    },

    // Update candidate status
    updateCandidateStatus: function(candidateId, newStatus) {
        this.ajaxRequest(`/api/candidate/${candidateId}/`, {
            method: 'PATCH',
            body: JSON.stringify({ status: newStatus })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                this.showSuccess('Candidate status updated successfully');
                // Update UI element
                var statusBadge = document.querySelector(`[data-candidate-id="${candidateId}"] .status-badge`);
                if (statusBadge) {
                    statusBadge.className = `badge status-badge bg-${newStatus}`;
                    statusBadge.textContent = newStatus.charAt(0).toUpperCase() + newStatus.slice(1);
                }
            } else {
                this.showError('Failed to update candidate status');
            }
        })
        .catch(error => {
            this.showError('Error updating candidate status: ' + error.message);
        });
    },

    // Bulk actions for candidates
    initializeBulkActions: function() {
        var selectAllCheckbox = document.getElementById('selectAll');
        var candidateCheckboxes = document.querySelectorAll('.candidate-checkbox');
        var bulkActionBtn = document.getElementById('bulkActionBtn');
        
        if (selectAllCheckbox) {
            selectAllCheckbox.addEventListener('change', function() {
                candidateCheckboxes.forEach(checkbox => {
                    checkbox.checked = this.checked;
                });
                RecruitmentDashboard.updateBulkActionButton();
            });
        }
        
        candidateCheckboxes.forEach(checkbox => {
            checkbox.addEventListener('change', function() {
                RecruitmentDashboard.updateBulkActionButton();
            });
        });
    },

    // Update bulk action button state
    updateBulkActionButton: function() {
        var checkedBoxes = document.querySelectorAll('.candidate-checkbox:checked');
        var bulkActionBtn = document.getElementById('bulkActionBtn');
        
        if (bulkActionBtn) {
            if (checkedBoxes.length > 0) {
                bulkActionBtn.disabled = false;
                bulkActionBtn.textContent = `Action (${checkedBoxes.length} selected)`;
            } else {
                bulkActionBtn.disabled = true;
                bulkActionBtn.textContent = 'Select candidates';
            }
        }
    },

    // Progress tracking for long operations
    trackProgress: function(jobId, progressCallback, completeCallback) {
        var checkProgress = () => {
            this.ajaxRequest(`/api/job-status/${jobId}/`)
                .then(response => response.json())
                .then(data => {
                    if (progressCallback) {
                        progressCallback(data);
                    }
                    
                    if (data.status === 'completed' || data.status === 'failed') {
                        if (completeCallback) {
                            completeCallback(data);
                        }
                    } else {
                        // Continue checking
                        setTimeout(checkProgress, 2000);
                    }
                })
                .catch(error => {
                    console.error('Error checking progress:', error);
                    if (completeCallback) {
                        completeCallback({ status: 'failed', error: error.message });
                    }
                });
        };
        
        checkProgress();
    },

    // Initialize keyboard shortcuts
    initializeKeyboardShortcuts: function() {
        document.addEventListener('keydown', function(e) {
            // Ctrl/Cmd + K for search focus
            if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
                e.preventDefault();
                var searchInput = document.querySelector('input[name="search"]');
                if (searchInput) {
                    searchInput.focus();
                    searchInput.select();
                }
            }
            
            // Escape to close modals
            if (e.key === 'Escape') {
                var openModals = document.querySelectorAll('.modal.show');
                openModals.forEach(modal => {
                    var modalInstance = bootstrap.Modal.getInstance(modal);
                    if (modalInstance) {
                        modalInstance.hide();
                    }
                });
            }
        });
    },

    // Initialize all dashboard functionality
    init: function() {
        this.initializeSearch();
        this.initializeBulkActions();
        this.initializeKeyboardShortcuts();
        
        // Add loading states to navigation
        var navLinks = document.querySelectorAll('.navbar-nav .nav-link');
        navLinks.forEach(link => {
            link.addEventListener('click', function() {
                if (this.href && this.href !== window.location.href) {
                    var spinner = document.createElement('span');
                    spinner.className = 'spinner-border spinner-border-sm ms-1';
                    this.appendChild(spinner);
                }
            });
        });
        
        console.log('Recruitment Dashboard initialized successfully');
    }
};

// Auto-initialize when DOM is ready
document.addEventListener('DOMContentLoaded', function() {
    RecruitmentDashboard.init();
});

// Global functions for template usage
function sendEmail(email) {
    if (email) {
        window.open(`mailto:${email}`, '_blank');
    } else {
        RecruitmentDashboard.showError('No email address provided');
    }
}

function makeCall(phone) {
    if (phone) {
        window.open(`tel:${phone}`, '_blank');
    } else {
        RecruitmentDashboard.showError('No phone number provided');
    }
}

function copyEmail(email) {
    RecruitmentDashboard.copyToClipboard(email);
}

function copyPhone(phone) {
    RecruitmentDashboard.copyToClipboard(phone);
}

// Export for ES6 modules if needed
if (typeof module !== 'undefined' && module.exports) {
    module.exports = RecruitmentDashboard;
}
