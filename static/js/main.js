// DOM Elements
const pdfInput = document.getElementById('pdfInput');
const fileName = document.getElementById('fileName');
const clearFileBtn = document.getElementById('clearFileBtn');
const runBtn = document.getElementById('runBtn');
const downloadSummaryBtn = document.getElementById('downloadSummaryBtn');
const statusText = document.getElementById('statusText');
const uploadArea = document.getElementById('uploadArea');
const textQueryEl = document.getElementById('textQuery');

const citationsBody = document.getElementById('citationsBody');
const overviewBody = document.getElementById('overviewBody');
const snippetsBody = document.getElementById('snippetsBody');
const evaluationBody = document.getElementById('evaluationBody');

const papersCount = document.getElementById('papersCount');
const snippetsCount = document.getElementById('snippetsCount');
const overallRating = document.getElementById('overallRating');
const lastRun = document.getElementById('lastRun');

let pipelineResult = null;
let pollInterval = null;

// Set year in footer
document.getElementById('yearSpan').textContent = new Date().getFullYear();

// File handling
function setFile(file) {
    if (!file) return;
    fileName.textContent = 'Selected: ' + file.name;
    statusText.textContent = 'File selected. Ready to run.';
}

pdfInput.addEventListener('change', () => {
    if (pdfInput.files && pdfInput.files[0]) {
        setFile(pdfInput.files[0]);
    } else {
        fileName.textContent = 'No file selected.';
        statusText.textContent = 'Waiting for input.';
    }
});

clearFileBtn.addEventListener('click', () => {
    pdfInput.value = '';
    fileName.textContent = 'No file selected.';
    statusText.textContent = 'Waiting for input.';
});

// Drag & Drop
['dragenter', 'dragover'].forEach(eventName => {
    uploadArea.addEventListener(eventName, (e) => {
        e.preventDefault();
        e.stopPropagation();
        uploadArea.classList.add('dragover');
    });
});

['dragleave', 'dragend'].forEach(eventName => {
    uploadArea.addEventListener(eventName, (e) => {
        e.preventDefault();
        e.stopPropagation();
        uploadArea.classList.remove('dragover');
    });
});

uploadArea.addEventListener('drop', (e) => {
    e.preventDefault();
    e.stopPropagation();
    uploadArea.classList.remove('dragover');

    const files = e.dataTransfer.files;
    if (files && files.length > 0) {
        const file = files[0];
        if (file.type === 'application/pdf') {
            setFile(file);
        } else {
            alert('Please drop a PDF file.');
        }
    }
});

// Run AMAR Pipeline
runBtn.addEventListener('click', async () => {
    const textQuery = textQueryEl.value.trim();

    if (!textQuery) {
        alert('Please enter a research question.');
        return;
    }

    runBtn.disabled = true;
    statusText.innerHTML = '<span class="loader"></span>Starting AMAR pipeline...';

    try {
        const formData = new FormData();
        formData.append('query', textQuery);
        formData.append('max_papers', '6');

        const response = await fetch('/api/amar/run', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            throw new Error('Failed to start pipeline');
        }

        const result = await response.json();
        console.log('Pipeline started:', result);

        // Start polling for status
        pollInterval = setInterval(checkStatus, 2000);

    } catch (err) {
        console.error(err);
        statusText.textContent = 'Error starting pipeline: ' + err.message;
        runBtn.disabled = false;
    }
});

// Check pipeline status
async function checkStatus() {
    try {
        const response = await fetch('/api/amar/status');
        const data = await response.json();

        // Update UI with progress
        statusText.innerHTML = '<span class="loader"></span>' + data.message + ' (' + data.progress + '%)';

        // Check if completed
        if (data.status === 'completed') {
            clearInterval(pollInterval);
            await fetchResults();
            statusText.textContent = '✅ Pipeline completed! You can now chat with RAG.';
            runBtn.disabled = false;
        }

        // Check if error
        if (data.status === 'error') {
            clearInterval(pollInterval);
            statusText.textContent = '❌ ' + data.message;
            runBtn.disabled = false;
        }

    } catch (err) {
        console.error('Status check error:', err);
    }
}

// Fetch final results
async function fetchResults() {
    try {
        const response = await fetch('/api/amar/result');
        const data = await response.json();

        console.log('Results received:', data);
        pipelineResult = data;
        renderResults(data);

    } catch (err) {
        console.error('Error fetching results:', err);
        statusText.textContent = '❌ Error fetching results';
    }
}

// Render results in UI
function renderResults(data) {
    // Update metadata
    papersCount.textContent = data.meta?.papers || 0;
    snippetsCount.textContent = data.meta?.snippets || 0;
    overallRating.textContent = data.meta?.overallRating || '–';
    lastRun.textContent = new Date().toLocaleTimeString();

    // Citations
    if (data.citations && data.citations.length > 0) {
        citationsBody.innerHTML = '<ul>' +
            data.citations.map(c => '<li>' + c + '</li>').join('') +
            '</ul>';
    } else {
        citationsBody.innerHTML = '<p>No citations found.</p>';
    }

    // Overview
    if (data.overview) {
        overviewBody.innerHTML = '<div>' + data.overview.replace(/\n/g, '<br>') + '</div>';
    } else {
        overviewBody.innerHTML = '<p>No overview generated.</p>';
    }

    // Snippets
    if (data.snippets && data.snippets.length > 0) {
        snippetsBody.innerHTML = '<ul>' +
            data.snippets.map(s => '<li>' + s + '</li>').join('') +
            '</ul>';
    } else {
        snippetsBody.innerHTML = '<p>No snippets found.</p>';
    }

    // Evaluation
    if (data.evaluation) {
        const e = data.evaluation;
        evaluationBody.innerHTML =
            '<p><strong>Score:</strong> ' + e.score + '</p>' +
            '<p><strong>Strengths:</strong> ' + e.strengths + '</p>' +
            '<p><strong>Weaknesses:</strong> ' + e.weaknesses + '</p>' +
            '<p><strong>Recommendation:</strong> ' + e.recommendation + '</p>';
    } else {
        evaluationBody.innerHTML = '<p>No evaluation available.</p>';
    }

    downloadSummaryBtn.disabled = false;
}

// Download results
downloadSummaryBtn.addEventListener('click', () => {
    if (!pipelineResult) {
        alert('No results to download yet.');
        return;
    }

    const dataStr = JSON.stringify(pipelineResult, null, 2);
    const blob = new Blob([dataStr], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'amar_results_' + Date.now() + '.json';
    a.click();
    URL.revokeObjectURL(url);
});