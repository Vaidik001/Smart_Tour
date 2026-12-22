

document.addEventListener('DOMContentLoaded', function() {
    initNavbar();
    initScrollReveal();
    initActiveNav();
    initAlerts();
    initSmoothScroll();
    initTripFormValidation();
    initRegisterFormValidation();
    initPasswordToggles();
    initCardAnimations();
});

/* ---- Navbar scroll effect ---- */
function initNavbar() {
    const nav = document.querySelector('.smarttour-nav');
    if (!nav) return;

    const hero = document.querySelector('.hero-section, .page-hero, .destination-hero');
    if (hero) {
        nav.classList.add('nav-over-hero');
        // Start transparent over hero
    } else {
        nav.classList.add('nav-scrolled');
    }

    const onScroll = () => {
        if (window.scrollY > 60) {
            nav.classList.add('nav-scrolled');
        } else if (hero) {
            nav.classList.remove('nav-scrolled');
        }
    };

    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
}

/* ---- Active navigation link ---- */
function initActiveNav() {
    const path = window.location.pathname;
    document.querySelectorAll('.smarttour-nav .nav-link, .smarttour-nav .dropdown-item').forEach(link => {
        const href = link.getAttribute('href');
        if (!href || href === '#') return;
        try {
            const linkPath = new URL(href, window.location.origin).pathname;
            if (path === linkPath || (linkPath !== '/' && path.startsWith(linkPath))) {
                link.classList.add('active');
                const parentDropdown = link.closest('.dropdown');
                if (parentDropdown) {
                    const toggle = parentDropdown.querySelector('.nav-link.dropdown-toggle');
                    if (toggle) toggle.classList.add('active');
                }
            }
        } catch (e) { /* ignore */ }
    });
}

/* ---- Scroll reveal ---- */
function initScrollReveal() {
    const revealEls = document.querySelectorAll('.reveal, .dest-card, .listing-card, .feature-card, .step-card, .experience-card, .discovery-panel');
    revealEls.forEach(el => el.classList.add('reveal'));

    const observer = new IntersectionObserver((entries) => {
        entries.forEach((entry, i) => {
            if (entry.isIntersecting) {
                setTimeout(() => entry.target.classList.add('visible'), i * 60);
                observer.unobserve(entry.target);
            }
        });
    }, { threshold: 0.08, rootMargin: '0px 0px -40px 0px' });

    document.querySelectorAll('.reveal').forEach(el => observer.observe(el));
}

/* ---- Images load only from existing database media paths ---- */

/* ---- Auto-dismiss alerts ---- */
function initAlerts() {
    document.querySelectorAll('.alert-dismissible').forEach(alert => {
        setTimeout(() => {
            try {
                const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
                if (bsAlert) bsAlert.close();
            } catch (e) { /* ignore */ }
        }, 5000);
    });
}

/* ---- Smooth scroll ---- */
function initSmoothScroll() {
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                e.preventDefault();
                target.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
        });
    });
}

/* ---- Card entrance animation (legacy support) ---- */
function initCardAnimations() {
    const cardObserver = new IntersectionObserver((entries, observer) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.style.opacity = '1';
                entry.target.style.transform = 'translateY(0)';
                observer.unobserve(entry.target);
            }
        });
    }, { threshold: 0.1, rootMargin: '0px 0px -50px 0px' });

    document.querySelectorAll('.destination-card, .hotel-card, .restaurant-card').forEach(card => {
        if (!card.classList.contains('reveal')) {
            card.style.opacity = '0';
            card.style.transform = 'translateY(20px)';
            card.style.transition = 'opacity 0.6s, transform 0.6s';
            cardObserver.observe(card);
        }
    });
}

/* ---- Trip form validation ---- */
function initTripFormValidation() {
    const tripForm = document.getElementById('trip-form');
    if (!tripForm) return;

    const travelDateInput = tripForm.querySelector('[name="travel_date"]');
    if (travelDateInput) {
        const todayStr = new Date().toISOString().split('T')[0];
        travelDateInput.setAttribute('min', todayStr);
    }

    tripForm.addEventListener('submit', function(e) {
        const budget = parseFloat(document.querySelector('[name="budget"]')?.value);
        const days = parseInt(document.querySelector('[name="days"]')?.value);
        const travelers = parseInt(document.querySelector('[name="travelers"]')?.value);
        const travelDate = travelDateInput?.value;
        const sourceSelect = document.querySelector('[name="source"]');
        const source = sourceSelect?.value?.trim();
        if (sourceSelect && !sourceSelect.disabled && !source) {
            e.preventDefault();
            alert('Please select your starting city / location (Source).');
            sourceSelect.focus();
            return;
        }

        const destSelect = document.querySelector('[name="destination"]');
        const destination = destSelect?.value?.trim();
        if (destSelect && !destination) {
            e.preventDefault();
            alert('Please select a destination.');
            destSelect.focus();
            return;
        }

        if (budget < 1000) {
            e.preventDefault();
            alert('Budget must be at least ₹1,000.');
            return;
        }
        if (days < 1 || days > 10) {
            e.preventDefault();
            alert('Trip duration must be between 1 and 10 days.');
            return;
        }
        if (travelers < 1) {
            e.preventDefault();
            alert('At least 1 traveler is required.');
            return;
        }
        if (travelDate) {
            const todayStr = new Date().toISOString().split('T')[0];
            if (travelDate < todayStr) {
                e.preventDefault();
                alert('Travel date cannot be in the past. Please select today or a future date.');
                return;
            }
        }
    });
}

/* ---- Register form validation ---- */
function initRegisterFormValidation() {
    const registerForm = document.getElementById('register-form');
    if (!registerForm) return;

    registerForm.addEventListener('submit', function(e) {
        const pw1 = document.querySelector('[name="password1"]')?.value;
        const pw2 = document.querySelector('[name="password2"]')?.value;
        if (pw1 !== pw2) {
            e.preventDefault();
            alert('Passwords do not match.');
            return;
        }
        if (pw1.length < 8) {
            e.preventDefault();
            alert('Password must be at least 8 characters.');
            return;
        }
    });
}

/* ---- Password visibility toggle ---- */
function initPasswordToggles() {
    document.querySelectorAll('.password-toggle-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            const wrapper = this.closest('.password-field-wrapper');
            const input = wrapper ? wrapper.querySelector('input') : null;
            const icon = this.querySelector('i');
            if (!input) return;

            const isHidden = input.type === 'password';
            input.type = isHidden ? 'text' : 'password';

            if (icon) {
                icon.classList.toggle('bi-eye', !isHidden);
                icon.classList.toggle('bi-eye-slash', isHidden);
            }

            this.setAttribute('aria-pressed', String(isHidden));
            const label = isHidden ? 'Hide password' : 'Show password';
            this.setAttribute('aria-label', label);
            this.setAttribute('title', label);
        });
    });
}

/* ---- Destination filter (client-side highlight) ---- */
function filterByDestination(selectEl) {
    if (selectEl.form) selectEl.form.submit();
}
