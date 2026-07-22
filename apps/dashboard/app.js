/**
 * StudioAI v1.0 Production Dashboard Application Logic.
 */

document.addEventListener('DOMContentLoaded', () => {
    fetchProviders();
    setupEventListeners();
});

function fetchProviders() {
    fetch('/api/v1/providers')
        .then(res => res.json())
        .then(providers => renderProviders(providers))
        .catch(err => {
            console.warn('Dashboard REST API offline, loading default matrix visualization.');
            renderDefaultProviders();
        });
}

function renderProviders(providers) {
    const grid = document.getElementById('providers-grid');
    if (!grid) return;
    grid.innerHTML = providers.map(p => `
        <div class="provider-card">
            <div class="provider-name">
                <span>${p.name}</span>
                <span class="badge ${p.supports_offline ? 'badge-review' : 'badge-active'}">
                    ${p.supports_offline ? 'OFFLINE' : 'CLOUD'}
                </span>
            </div>
            <p style="font-size: 0.8rem; color: #94a3b8; margin: 8px 0;">Strengths: ${p.strengths.join(', ')}</p>
            <div style="display: flex; justify-content: space-between; font-size: 0.8rem;">
                <span>Speed Rating: ${p.speed_rating}/10</span>
                <span>$${p.cost_per_1k_tokens}/1k tok</span>
            </div>
        </div>
    `).join('');
}

function renderDefaultProviders() {
    const defaults = [
        { name: 'ChatGPT', strengths: ['architecture', 'review'], speed_rating: 7.0, cost_per_1k_tokens: 0.005, supports_offline: false },
        { name: 'Gemini', strengths: ['research', 'long_context'], speed_rating: 8.0, cost_per_1k_tokens: 0.001, supports_offline: false },
        { name: 'Groq', strengths: ['speed', 'coding'], speed_rating: 10.0, cost_per_1k_tokens: 0.0008, supports_offline: false },
        { name: 'Ollama', strengths: ['offline', 'privacy'], speed_rating: 6.0, cost_per_1k_tokens: 0.0, supports_offline: true },
        { name: 'Claude', strengths: ['writing', 'documentation'], speed_rating: 7.5, cost_per_1k_tokens: 0.003, supports_offline: false },
        { name: 'DeepSeek', strengths: ['architecture', 'coding'], speed_rating: 8.5, cost_per_1k_tokens: 0.001, supports_offline: false },
    ];
    renderProviders(defaults);
}

function setupEventListeners() {
    const btnRef = document.getElementById('btn-refresh');
    if (btnRef) {
        btnRef.addEventListener('click', () => {
            fetchProviders();
        });
    }
}
