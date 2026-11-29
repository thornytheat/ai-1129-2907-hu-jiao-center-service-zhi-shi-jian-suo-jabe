(() => {
    'use strict';
    const $ = id => document.getElementById(id);
    const scene = $('fu-scenario');
    let transcript = [];

    function node(tag, text, name) {
        const el = document.createElement(tag);
        el.textContent = text;
        if (name) el.className = name;
        return el;
    }

    async function request(path, options) {
        const response = await fetch(path, options);
        if (!response.ok) {
            const detail = await response.json().catch(() => ({}));
            throw new Error(detail.detail || `请求失败（${response.status}）`);
        }
        return response.json();
    }

    function showQuestions(data) {
        const box = $('fu-questions');
        box.replaceChildren();
        if (data.handoff) {
            box.append(node('p', data.handoff_reason, 'fu-handoff'));
            return;
        }
        if (!data.questions.length) {
            box.append(node('p', '当前证据已足够，无需继续追问。', 'fu-empty'));
            return;
        }
        const list = node('ol', '', 'fu-list');
        for (const plan of data.questions) {
            const item = node('li', '', 'fu-item');
            item.append(
                node('h4', `${plan.preference} · ${plan.symptom}`, 'fu-question'),
                node('p', plan.wording, 'fu-wording'),
                node('p', `${plan.rationale}；答有可指引 ${plan.branches['答有可指引']} 条，答无可指引 ${plan.branches['答无可指引']} 条。`, 'fu-rationale'),
            );
            const actions = node('div', '', 'fu-actions');
            for (const confirmed of [true, false]) {
                const button = node('button', confirmed ? '客户答有' : '客户答没有', 'fu-answer');
                button.type = 'button';
                button.addEventListener('click', () => answer(plan.symptom, confirmed));
                actions.append(button);
            }
            item.append(actions);
            list.append(item);
        }
        box.append(list);
    }

    function showQuotes(data) {
        const box = $('fu-quotes');
        box.replaceChildren();
        if (!data.approved_quotes.length) {
            box.append(node('p', '尚无获准口播原话。', 'fu-empty'));
            return;
        }
        const list = node('ul', '', 'fu-quote-list');
        for (const quote of data.approved_quotes) {
            const item = node('li', '', 'fu-quote');
            item.append(
                node('strong', `${quote.uid} · ${quote.title}`, 'fu-quote-title'),
                node('p', quote.quote, 'fu-quote-script'),
                node('small', `生效 ${quote.effective} · 版本 ${quote.seq} · SHA-256 ${quote.fingerprint.slice(0, 16)}…`, 'fu-quote-meta'),
            );
            list.append(item);
        }
        box.append(list);
    }

    function showCandidates(data) {
        const box = $('fu-candidates');
        box.replaceChildren();
        const list = node('ul', '', 'fu-candidate-list');
        for (const item of data.candidates) {
            list.append(node('li', `${item.uid} · ${item.state}`, 'fu-candidate'));
        }
        box.append(list);
    }

    function showTranscript(data) {
        const box = $('fu-transcript');
        box.replaceChildren();
        if (!data.transcript.length) {
            box.append(node('p', '尚无答复记录。', 'fu-empty'));
            return;
        }
        const list = node('ol', '', 'fu-transcript-list');
        for (const turn of data.transcript) {
            list.append(node('li', `${turn.wording} → ${turn.confirmed ? '答有' : '答没有'}`, 'fu-turn'));
        }
        box.append(list);
    }

    async function load() {
        transcript = [];
        $('fu-status').textContent = '正在构建追问会话';
        try {
            const data = await request(`/api/follow-up/${encodeURIComponent(scene.value)}`);
            render(data);
            $('fu-status').textContent = data.handoff ? '证据不足，转人工' : '追问就绪';
        } catch (error) {
            $('fu-status').textContent = error.message;
        }
    }

    async function answer(symptom, confirmed) {
        $('fu-status').textContent = '正在重算追问与口播依据';
        try {
            const data = await request(`/api/follow-up/${encodeURIComponent(scene.value)}/answer`, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({symptom, confirmed, transcript}),
            });
            transcript = data.transcript;
            render(data);
            $('fu-status').textContent = data.handoff ? '证据不足，转人工' :
                (data.approved_quotes.length ? '已取得获准原话' : '已登记答复，继续追问');
        } catch (error) {
            $('fu-status').textContent = error.message;
        }
    }

    function render(data) {
        $('fu-summary').textContent = data.summary;
        $('fu-metric-candidates').textContent = data.metrics['授权候选'];
        $('fu-metric-questions').textContent = data.metrics['可追问症状'];
        $('fu-metric-quotes').textContent = data.metrics['获准口播'];
        $('fu-metric-handoff').textContent = data.metrics['转人工'];
        showQuestions(data);
        showQuotes(data);
        showCandidates(data);
        showTranscript(data);
    }

    $('fu-form').addEventListener('submit', event => {
        event.preventDefault();
        load();
    });
    $('fu-reset').addEventListener('click', load);
    fetch('/api/scenarios').then(reply => reply.json()).then(index => {
        for (const entry of index.items) {
            const option = node('option', entry.label);
            option.value = entry.id;
            scene.add(option);
        }
        if (index.items.some(item => item.id === 'followup')) scene.value = 'followup';
        scene.disabled = false;
        load();
    }).catch(error => { $('fu-status').textContent = error.message; });
})();
