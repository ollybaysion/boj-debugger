/* ── DOM refs ── */
const $ = id => document.getElementById(id);
const problemIdInput = $('problemId');
const fetchBtn       = $('fetchBtn');
const codeInput      = $('codeInput');
const analyzeBtn     = $('analyzeBtn');
const outputArea     = $('outputArea');

const preview      = $('problemPreview');
const problemTitle = $('problemTitle');
const problemTier  = $('problemTier');
const problemDesc  = $('problemDesc');
const problemTime  = $('problemTime');
const problemMem   = $('problemMemory');
const problemTags  = $('problemTags');

let currentProblem = null;

/* ── Enable/disable analyze button ── */
function updateAnalyzeBtn() {
  analyzeBtn.disabled = !(currentProblem && codeInput.value.trim());
}
codeInput.addEventListener('input', updateAnalyzeBtn);

/* ── Tab key in textarea ── */
codeInput.addEventListener('keydown', e => {
  if (e.key === 'Tab') {
    e.preventDefault();
    const start = codeInput.selectionStart;
    const end = codeInput.selectionEnd;
    codeInput.value = codeInput.value.substring(0, start) + '    ' + codeInput.value.substring(end);
    codeInput.selectionStart = codeInput.selectionEnd = start + 4;
  }
});

/* ── Tier color mapping ── */
function getTierClass(tier) {
  if (tier.startsWith('bronze'))   return 'bronze';
  if (tier.startsWith('silver'))   return 'silver';
  if (tier.startsWith('gold'))     return 'gold';
  if (tier.startsWith('platinum')) return 'platinum';
  if (tier.startsWith('diamond'))  return 'diamond';
  if (tier.startsWith('ruby'))     return 'ruby';
  return '';
}

/* ── Fetch Problem ── */
fetchBtn.addEventListener('click', async () => {
  const id = problemIdInput.value.trim();
  if (!id) return;

  fetchBtn.disabled = true;
  fetchBtn.textContent = '불러오는 중...';
  preview.classList.add('hidden');

  try {
    const res = await fetch(`/api/problem/${id}`);
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || `HTTP ${res.status}`);
    }
    currentProblem = await res.json();

    // Display preview
    problemTitle.textContent = `#${currentProblem.problem_id} ${currentProblem.title}`;

    const tierClass = getTierClass(currentProblem.tier);
    problemTier.textContent = currentProblem.tier || 'unrated';
    problemTier.className = 'tier-badge ' + tierClass;

    problemDesc.textContent = currentProblem.description.substring(0, 300)
      + (currentProblem.description.length > 300 ? '...' : '');

    problemTime.textContent = `시간: ${currentProblem.time_limit}`;
    problemMem.textContent = `메모리: ${currentProblem.memory_limit}`;

    problemTags.innerHTML = currentProblem.tags
      .map(t => `<span class="tag">${t}</span>`).join('');

    preview.classList.remove('hidden');
    updateAnalyzeBtn();
  } catch (e) {
    outputArea.innerHTML = `<div class="error-msg">문제를 불러올 수 없습니다: ${e.message}</div>`;
    currentProblem = null;
  } finally {
    fetchBtn.disabled = false;
    fetchBtn.textContent = '문제 불러오기';
  }
});

/* ── Enter key to fetch ── */
problemIdInput.addEventListener('keydown', e => {
  if (e.key === 'Enter') fetchBtn.click();
});

/* ── Analyze Code ── */
analyzeBtn.addEventListener('click', async () => {
  if (!currentProblem || !codeInput.value.trim()) return;

  const model = document.querySelector('input[name="model"]:checked').value;

  analyzeBtn.disabled = true;
  analyzeBtn.textContent = '분석 중...';
  outputArea.innerHTML = '<div class="loading"><div class="spinner"></div>AI가 코드를 분석하고 있습니다...</div>';

  let fullText = '';

  try {
    const res = await fetch('/api/debug', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        problem_id: currentProblem.problem_id,
        code: codeInput.value,
        language: 'cpp',
        model: model,
      }),
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || `HTTP ${res.status}`);
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    outputArea.innerHTML = '<div class="markdown-body" id="streamOutput"></div>';
    const streamOutput = $('streamOutput');

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop();

      for (const line of lines) {
        if (!line.startsWith('data: ')) continue;
        const jsonStr = line.slice(6);
        try {
          const data = JSON.parse(jsonStr);
          if (data.done) break;
          if (data.error) throw new Error(data.error);
          if (data.text) {
            fullText += data.text;
            streamOutput.innerHTML = marked.parse(fullText);
            // Highlight code blocks
            streamOutput.querySelectorAll('pre code').forEach(el => {
              if (!el.dataset.highlighted) {
                hljs.highlightElement(el);
                el.dataset.highlighted = 'true';
              }
            });
          }
        } catch (e) {
          if (e.message && !e.message.includes('JSON'))
            throw e;
        }
      }
    }

    // Final render
    if (fullText) {
      streamOutput.innerHTML = marked.parse(fullText);
      streamOutput.querySelectorAll('pre code').forEach(el => hljs.highlightElement(el));
    }

  } catch (e) {
    outputArea.innerHTML = `<div class="error-msg">분석 실패: ${e.message}</div>`;
  } finally {
    analyzeBtn.disabled = false;
    analyzeBtn.textContent = '분석 시작';
    updateAnalyzeBtn();
  }
});
