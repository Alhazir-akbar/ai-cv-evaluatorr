// State management
let currentJobId = null;
let pollingInterval = null;
let logsInterval = null;
let lastLogTimestamp = null;

// DOM Elements
const uploadForm = document.getElementById('uploadForm');
const uploadBtn = document.getElementById('uploadBtn');
const uploadStatus = document.getElementById('uploadStatus');
const cvFileInput = document.getElementById('cvFile');
const projectFileInput = document.getElementById('projectFile');
const cvFileInfo = document.getElementById('cvFileInfo');
const projectFileInfo = document.getElementById('projectFileInfo');

// Job Status Elements
const jobStatusSection = document.getElementById('jobStatusSection');
const jobIdElement = document.getElementById('jobId');
const jobStatusElement = document.getElementById('jobStatus');
const jobStageElement = document.getElementById('jobStage');
const progressBar = document.getElementById('progressBar');
const progressText = document.getElementById('progressText');

// Results Elements
const resultsSection = document.getElementById('resultsSection');
const recommendationElement = document.getElementById('recommendation');
const cvScoreElement = document.getElementById('cvScore');
const projectScoreElement = document.getElementById('projectScore');
const cvFeedbackElement = document.getElementById('cvFeedback');
const projectFeedbackElement = document.getElementById('projectFeedback');
const overallSummaryElement = document.getElementById('overallSummary');
const processingTimeElement = document.getElementById('processingTime');
const tokensUsedElement = document.getElementById('tokensUsed');
const totalCostElement = document.getElementById('totalCost');

// Logs Elements
const logsContainer = document.getElementById('logsContainer');
const logCountElement = document.getElementById('logCount');

// File input handlers
cvFileInput.addEventListener('change', (e) => {
    if (e.target.files.length > 0) {
        const file = e.target.files[0];
        cvFileInfo.textContent = `${file.name} (${formatFileSize(file.size)})`;
    }
});

projectFileInput.addEventListener('change', (e) => {
    if (e.target.files.length > 0) {
        const file = e.target.files[0];
        projectFileInfo.textContent = `${file.name} (${formatFileSize(file.size)})`;
    }
});

// Upload form handler
uploadForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const cvFile = cvFileInput.files[0];
    const projectFile = projectFileInput.files[0];
    
    if (!cvFile || !projectFile) {
        showStatus('Please select both files', 'error');
        return;
    }
    
    // Disable form
    uploadBtn.disabled = true;
    uploadBtn.innerHTML = '<span class="loading-spinner"></span> Uploading...';
    showStatus('Uploading documents...', 'loading');
    
    try {
        // Step 1: Upload CV
        const cvFormData = new FormData();
        cvFormData.append('file', cvFile);
        
        const cvResponse = await fetch('/api/v1/upload/cv', {
            method: 'POST',
            body: cvFormData
        });
        
        if (!cvResponse.ok) {
            throw new Error('Failed to upload CV');
        }
        
        const cvData = await cvResponse.json();
        console.log('CV uploaded:', cvData);
        
        // Step 2: Upload Project
        const projectFormData = new FormData();
        projectFormData.append('file', projectFile);
        
        const projectResponse = await fetch('/api/v1/upload/project', {
            method: 'POST',
            body: projectFormData
        });
        
        if (!projectResponse.ok) {
            throw new Error('Failed to upload project');
        }
        
        const projectData = await projectResponse.json();
        console.log('Project uploaded:', projectData);
        
        // Step 3: Create evaluation job
        showStatus('Creating evaluation job...', 'loading');
        
        const evalResponse = await fetch('/api/v1/evaluate', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                cv_document_id: cvData.document_id,
                project_document_id: projectData.document_id
            })
        });
        
        if (!evalResponse.ok) {
            throw new Error('Failed to create evaluation job');
        }
        
        const evalData = await evalResponse.json();
        console.log('Evaluation job created:', evalData);
        
        // Start monitoring
        currentJobId = evalData.job_id;
        showStatus('Evaluation started! Job ID: ' + currentJobId, 'success');
        
        // Show job status section
        jobStatusSection.style.display = 'block';
        jobIdElement.textContent = currentJobId;
        
        // Start polling
        startPolling();
        startLogsPolling();
        
    } catch (error) {
        console.error('Upload error:', error);
        showStatus('Error: ' + error.message, 'error');
        uploadBtn.disabled = false;
        uploadBtn.textContent = 'Upload & Start Evaluation';
    }
});

// Status polling
function startPolling() {
    // Clear existing interval
    if (pollingInterval) {
        clearInterval(pollingInterval);
    }
    
    // Poll immediately
    pollJobStatus();
    
    // Then poll every 2 seconds
    pollingInterval = setInterval(pollJobStatus, 2000);
}

async function pollJobStatus() {
    if (!currentJobId) return;
    
    try {
        const response = await fetch(`/api/v1/evaluate/${currentJobId}/status`);
        
        if (!response.ok) {
            throw new Error('Failed to fetch job status');
        }
        
        const data = await response.json();
        updateJobStatus(data);
        
        // If completed, fetch results
        if (data.status === 'completed') {
            clearInterval(pollingInterval);
            await fetchResults();
        } else if (data.status === 'failed') {
            clearInterval(pollingInterval);
            showStatus('Evaluation failed: ' + (data.error_message || 'Unknown error'), 'error');
            uploadBtn.disabled = false;
            uploadBtn.textContent = 'Upload & Start Evaluation';
        }
        
    } catch (error) {
        console.error('Polling error:', error);
    }
}

function updateJobStatus(data) {
    // Update status badge
    jobStatusElement.textContent = data.status;
    jobStatusElement.className = `value status-badge ${data.status}`;
    
    // Update stage
    jobStageElement.textContent = data.current_stage || '-';
    
    // Update progress
    const progress = Math.round(data.progress_percentage || 0);
    progressBar.style.width = progress + '%';
    progressText.textContent = progress + '%';
}

async function fetchResults() {
    try {
        const response = await fetch(`/api/v1/evaluate/${currentJobId}/result`);
        
        if (!response.ok) {
            throw new Error('Failed to fetch results');
        }
        
        const data = await response.json();
        displayResults(data);
        
        // Re-enable form
        uploadBtn.disabled = false;
        uploadBtn.textContent = 'Upload & Start Evaluation';
        
    } catch (error) {
        console.error('Results error:', error);
        showStatus('Error fetching results: ' + error.message, 'error');
    }
}

function displayResults(data) {
    // Show results section
    resultsSection.style.display = 'block';
    
    // Recommendation
    recommendationElement.textContent = data.recommendation || '-';
    recommendationElement.className = `recommendation-badge ${data.recommendation}`;
    
    // Scores
    cvScoreElement.textContent = data.cv_match_rate ? data.cv_match_rate.toFixed(0) + '%' : '-';
    projectScoreElement.textContent = data.project_score ? data.project_score.toFixed(0) + '%' : '-';
    
    // Feedback
    cvFeedbackElement.textContent = data.cv_feedback || '-';
    projectFeedbackElement.textContent = data.project_feedback || '-';
    overallSummaryElement.textContent = data.overall_summary || '-';
    
    // Meta
    processingTimeElement.textContent = data.processing_time_seconds ? data.processing_time_seconds.toFixed(1) : '-';
    tokensUsedElement.textContent = data.total_tokens_used || '-';
    totalCostElement.textContent = data.total_cost ? data.total_cost.toFixed(4) : '-';
    
    // Scroll to results
    resultsSection.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

// Logs polling
function startLogsPolling() {
    // Clear existing interval
    if (logsInterval) {
        clearInterval(logsInterval);
    }
    
    // Clear logs container
    logsContainer.innerHTML = '';
    lastLogTimestamp = null;
    
    // Poll immediately
    pollLogs();
    
    // Then poll every 2 seconds
    logsInterval = setInterval(pollLogs, 2000);
}

async function pollLogs() {
    try {
        let url = '/api/v1/logs/recent?limit=100';
        if (lastLogTimestamp) {
            url += `&since_timestamp=${encodeURIComponent(lastLogTimestamp)}`;
        }
        
        const response = await fetch(url);
        
        if (!response.ok) {
            throw new Error('Failed to fetch logs');
        }
        
        const data = await response.json();
        
        // Show Redis status
        const redisStatus = data.redis_available !== false;
        updateRedisStatus(redisStatus, data.source || 'unknown');
        
        if (data.logs && data.logs.length > 0) {
            // Remove placeholder if exists
            const placeholder = logsContainer.querySelector('.log-placeholder');
            if (placeholder) {
                placeholder.remove();
            }
            
            // Append new logs
            data.logs.forEach(log => {
                appendLog(log);
                lastLogTimestamp = log.timestamp;
            });
            
            // Update count
            const totalLogs = logsContainer.querySelectorAll('.log-entry').length;
            const totalAvailable = data.total_available || totalLogs;
            logCountElement.textContent = `${totalLogs} / ${totalAvailable} entries (${data.source || 'unknown'})`;
            
            // Auto-scroll to bottom
            logsContainer.scrollTop = logsContainer.scrollHeight;
        }
        
    } catch (error) {
        console.error('Logs polling error:', error);
        appendLog({
            timestamp: new Date().toISOString(),
            level: 'ERROR',
            message: `Failed to fetch logs: ${error.message}`,
            source: 'frontend'
        });
    }
}

function updateRedisStatus(isAvailable, source) {
    // Add or update status banner
    let statusBanner = document.querySelector('.logs-status-banner');
    if (!statusBanner) {
        statusBanner = document.createElement('div');
        statusBanner.className = 'logs-status-banner';
        logsContainer.parentElement.insertBefore(statusBanner, logsContainer);
    }
    
    if (!isAvailable) {
        statusBanner.innerHTML = `
            <span style="color: #ff9800;"> Redis Unavailable</span> - 
            Using in-memory logging (limited to 500 entries)
        `;
        statusBanner.style.cssText = 'padding: 0.5rem; background: #fff3e0; border: 1px solid #ff9800; border-radius: 4px; margin-bottom: 0.5rem; font-size: 0.9rem;';
    } else {
        statusBanner.innerHTML = `
            <span style="color: #4caf50;">✓ Redis Connected</span> - 
            Full logging available
        `;
        statusBanner.style.cssText = 'padding: 0.5rem; background: #e8f5e9; border: 1px solid #4caf50; border-radius: 4px; margin-bottom: 0.5rem; font-size: 0.9rem;';
    }
}

function appendLog(log) {
    const logEntry = document.createElement('div');
    logEntry.className = `log-entry log-level-${(log.level || 'INFO').toLowerCase()}`;
    
    const timestamp = new Date(log.timestamp).toLocaleTimeString();
    const level = log.level || 'INFO';
    const message = log.message || '';
    const source = log.source || 'app';
    
    // Add different styling based on log level
    let levelClass = 'log-level';
    let levelIcon = '•';
    
    switch(level.toUpperCase()) {
        case 'ERROR':
            levelClass += ' level-error';
            levelIcon = '❌';
            break;
        case 'WARNING':
            levelClass += ' level-warning';
            levelIcon = '';
            break;
        case 'SUCCESS':
        case 'INFO':
            levelClass += ' level-info';
            levelIcon = '✓';
            break;
        case 'DEBUG':
            levelClass += ' level-debug';
            levelIcon = '🐛';
            break;
        default:
            levelClass += ' level-default';
    }
    
    logEntry.innerHTML = `
        <span class="log-timestamp">[${timestamp}]</span>
        <span class="${levelClass}">${levelIcon} ${level}</span>
        <span class="log-source">[${source}]</span>
        <span class="log-message">${escapeHtml(message)}</span>
    `;
    
    logsContainer.appendChild(logEntry);
    
    // Limit total logs in DOM (performance)
    const allLogs = logsContainer.querySelectorAll('.log-entry');
    if (allLogs.length > 500) {
        allLogs[0].remove();
    }
}

// Utility functions
function showStatus(message, type) {
    uploadStatus.textContent = message;
    uploadStatus.className = `status-message ${type}`;
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Initialize logs polling on page load
window.addEventListener('load', () => {
    startLogsPolling();
});
