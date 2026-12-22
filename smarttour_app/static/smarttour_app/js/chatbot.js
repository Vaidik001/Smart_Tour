/**
 * SmartTour — Static Predefined FAQ Chat Assistant
 * Operates purely on predefined questions and answers fetched from the Django database.
 * No AI APIs, external services, or free-text conversing.
 */

(function () {
    'use strict';

    // Strict Admin Isolation: Never run inside /admin/
    if (window.location.pathname.startsWith('/admin/')) {
        return;
    }

    let faqs = [];
    let isFetched = false;
    let isLoading = false;

    // DOM Elements
    let rootEl, launcherEl, panelEl, closeBtnEl, bodyEl;
    let viewQuestionsEl, viewAnswerEl;
    let questionsContainerEl, userQuestionEl, botAnswerEl, backBtnEl;
    let iconOpenEl, iconCloseEl;

    function escapeHtml(text) {
        if (!text) return '';
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    function initElements() {
        rootEl = document.getElementById('st-chatbot-root');
        launcherEl = document.getElementById('st-chatbot-launcher');
        panelEl = document.getElementById('st-chatbot-panel');
        closeBtnEl = document.getElementById('st-chatbot-close');
        bodyEl = document.getElementById('st-chatbot-body');

        viewQuestionsEl = document.getElementById('st-chatbot-view-questions');
        viewAnswerEl = document.getElementById('st-chatbot-view-answer');
        questionsContainerEl = document.getElementById('st-chatbot-questions-container');
        userQuestionEl = document.getElementById('st-chatbot-user-question');
        botAnswerEl = document.getElementById('st-chatbot-bot-answer');
        backBtnEl = document.getElementById('st-chatbot-back-btn');

        if (launcherEl) {
            iconOpenEl = launcherEl.querySelector('.st-chat-icon-open');
            iconCloseEl = launcherEl.querySelector('.st-chat-icon-close');
        }
    }

    async function loadFAQs() {
        if (isFetched || isLoading) return;
        isLoading = true;

        try {
            const response = await fetch('/api/faqs/', {
                method: 'GET',
                headers: {
                    'Accept': 'application/json',
                },
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            faqs = Array.isArray(data.faqs) ? data.faqs : [];
            isFetched = true;
            renderQuestions();
        } catch (error) {
            console.error('SmartTour FAQ Assistant: Failed to load FAQs', error);
            if (questionsContainerEl) {
                questionsContainerEl.innerHTML = `
                    <div class="text-center py-3 text-muted small">
                        <i class="bi bi-exclamation-circle text-warning d-block mb-1 fs-5"></i>
                        Unable to load questions right now. Please try again later.
                    </div>
                `;
            }
        } finally {
            isLoading = false;
        }
    }

    function renderQuestions() {
        if (!questionsContainerEl) return;

        if (faqs.length === 0) {
            questionsContainerEl.innerHTML = `
                <div class="text-center py-3 text-muted small">
                    <i class="bi bi-info-circle text-muted d-block mb-1 fs-5"></i>
                    No FAQ questions currently available.
                </div>
            `;
            return;
        }

        const buttonsHtml = faqs.map((faq, index) => `
            <button type="button" class="st-chatbot-q-btn" data-faq-index="${index}">
                <span>${escapeHtml(faq.question)}</span>
                <i class="bi bi-chevron-right"></i>
            </button>
        `).join('');

        questionsContainerEl.innerHTML = buttonsHtml;

        // Bind click events to question buttons
        questionsContainerEl.querySelectorAll('.st-chatbot-q-btn').forEach(btn => {
            btn.addEventListener('click', function () {
                const idx = parseInt(this.getAttribute('data-faq-index'), 10);
                if (!isNaN(idx) && faqs[idx]) {
                    displayAnswer(faqs[idx]);
                }
            });
        });
    }

    function displayAnswer(faq) {
        if (!userQuestionEl || !botAnswerEl || !viewQuestionsEl || !viewAnswerEl) return;

        userQuestionEl.textContent = faq.question;
        botAnswerEl.textContent = faq.answer;

        viewQuestionsEl.classList.add('d-none');
        viewAnswerEl.classList.remove('d-none');

        if (bodyEl) {
            bodyEl.scrollTop = 0;
        }
    }

    function showQuestionList() {
        if (!viewQuestionsEl || !viewAnswerEl) return;

        viewAnswerEl.classList.add('d-none');
        viewQuestionsEl.classList.remove('d-none');

        if (bodyEl) {
            bodyEl.scrollTop = 0;
        }
    }

    function toggleChat(forceState) {
        if (!panelEl || !launcherEl) return;

        const isOpen = forceState !== undefined ? forceState : !panelEl.classList.contains('is-open');

        if (isOpen) {
            panelEl.classList.add('is-open');
            panelEl.setAttribute('aria-hidden', 'false');
            if (iconOpenEl) iconOpenEl.classList.add('d-none');
            if (iconCloseEl) iconCloseEl.classList.remove('d-none');

            // Load FAQs if not yet loaded
            if (!isFetched) {
                loadFAQs();
            }
        } else {
            panelEl.classList.remove('is-open');
            panelEl.setAttribute('aria-hidden', 'true');
            if (iconOpenEl) iconOpenEl.classList.remove('d-none');
            if (iconCloseEl) iconCloseEl.classList.add('d-none');
        }
    }

    function bindEvents() {
        if (launcherEl) {
            launcherEl.addEventListener('click', function (e) {
                e.stopPropagation();
                toggleChat();
            });
        }

        if (closeBtnEl) {
            closeBtnEl.addEventListener('click', function (e) {
                e.stopPropagation();
                toggleChat(false);
            });
        }

        if (backBtnEl) {
            backBtnEl.addEventListener('click', function (e) {
                e.stopPropagation();
                showQuestionList();
            });
        }

        // Close on Escape key press
        document.addEventListener('keydown', function (e) {
            if (e.key === 'Escape' && panelEl && panelEl.classList.contains('is-open')) {
                toggleChat(false);
            }
        });
    }

    function init() {
        initElements();
        if (!rootEl) return;

        bindEvents();

        // Eagerly fetch active FAQs in the background so they are ready instantly
        loadFAQs();
    }

    // Initialize once DOM is fully ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
