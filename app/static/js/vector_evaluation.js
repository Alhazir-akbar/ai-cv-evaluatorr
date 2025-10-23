// Vector Evaluation - Multi-step flow JavaScript

// State management
let currentStep = 1;
let selectedJobRequirementId = null;
let selectedJobRequirementTitle = null;
let skills = [];
let savedJobs = [];

// Dummy Job Templates (Frontend only)
const jobTemplates = [
    {
        id: 'template_backend',
        title: 'Junior Backend Engineer',
        description: 'Looking for an experienced backend engineer with strong expertise in Python, FastAPI, and microservices architecture. Responsible for designing and implementing scalable APIs, optimizing database queries, and mentoring junior developers.',
        required_skills: ['Python', 'FastAPI', 'PostgreSQL', 'Docker', 'Redis', 'AWS'],
        experience_level: 'junior',
        icon: '💻'
    },
    {
        id: 'template_frontend',
        title: 'Frontend Developer',
        description: 'Seeking a creative frontend developer proficient in React and modern JavaScript. Build responsive, user-friendly interfaces with clean code. Experience with state management and testing is a plus.',
        required_skills: ['React', 'JavaScript', 'TypeScript', 'CSS', 'HTML', 'Redux'],
        experience_level: 'mid',
        icon: '🎨'
    },
    {
        id: 'template_fullstack',
        title: 'Full Stack Developer',
        description: 'Full stack developer needed for end-to-end web application development. Must be comfortable with both frontend and backend technologies. Experience with modern frameworks and cloud platforms required.',
        required_skills: ['JavaScript', 'Node.js', 'React', 'MongoDB', 'Express', 'Git'],
        experience_level: 'mid',
        icon: '🚀'
    },
    {
        id: 'template_devops',
        title: 'DevOps Engineer',
        description: 'DevOps engineer to manage CI/CD pipelines, infrastructure automation, and cloud deployments. Strong knowledge of containerization, orchestration, and monitoring tools essential.',
        required_skills: ['Docker', 'Kubernetes', 'AWS', 'Jenkins', 'Terraform', 'Linux'],
        experience_level: 'senior',
        icon: '⚙️'
    },
    {
        id: 'template_data',
        title: 'Data Scientist',
        description: 'Data scientist with expertise in machine learning and statistical analysis. Experience with Python, data visualization, and building predictive models. Ability to communicate insights to non-technical stakeholders.',
        required_skills: ['Python', 'Machine Learning', 'SQL', 'Pandas', 'TensorFlow', 'Statistics'],
        experience_level: 'mid',
        icon: '📊'
    },
    {
        id: 'template_mobile',
        title: 'Mobile App Developer',
        description: 'Mobile developer experienced in building cross-platform applications. Proficiency in React Native or Flutter required. Must understand mobile UI/UX principles and app store deployment.',
        required_skills: ['React Native', 'Flutter', 'JavaScript', 'Mobile UI', 'API Integration'],
        experience_level: 'mid',
        icon: '📱'
    }
];

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    console.log('Vector Evaluation initialized');
    
    // Setup event listeners
    setupEventListeners();
    
    // Load templates
    loadTemplates();
    
    // Load saved jobs
    loadSavedJobs();
    
    // Show initial step
    showStep(1);
});

function setupEventListeners() {
    // Job requirement form
    const jobForm = document.getElementById('jobRequirementForm');
    if (jobForm) {
        jobForm.addEventListener('submit', handleJobRequirementSubmit);
    }
    
    // Skills input
    const skillsInput = document.getElementById('requiredSkillsInput');
    if (skillsInput) {
        skillsInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                addSkill(skillsInput.value.trim());
                skillsInput.value = '';
            }
        });
    }
    
    // CV upload form
    const uploadForm = document.getElementById('uploadCVForm');
    if (uploadForm) {
        uploadForm.addEventListener('submit', handleCVUpload);
    }
    
    // File input
    const cvFileInput = document.getElementById('cvFile');
    if (cvFileInput) {
        cvFileInput.addEventListener('change', function(e) {
            const file = e.target.files[0];
            if (file) {
                document.getElementById('cvFileInfo').textContent = 
                    `${file.name} (${formatFileSize(file.size)})`;
            }
        });
    }
}

// Step navigation
function showStep(step) {
    currentStep = step;
    
    // Update step indicator
    document.querySelectorAll('.step').forEach((el, index) => {
        el.classList.remove('active', 'completed');
        if (index + 1 < step) {
            el.classList.add('completed');
        } else if (index + 1 === step) {
            el.classList.add('active');
        }
    });
    
    // Show/hide panels
    document.querySelectorAll('.step-panel').forEach((panel, index) => {
        panel.classList.toggle('active', index + 1 === step);
    });
}

function backToStep(step) {
    showStep(step);
}

// Tab switching
function showTab(tabName) {
    const createTab = document.getElementById('createJobTab');
    const savedTab = document.getElementById('savedJobsTab');
    const createBtn = document.getElementById('tabCreate');
    const savedBtn = document.getElementById('tabSaved');
    
    if (tabName === 'create') {
        createTab.style.display = 'block';
        savedTab.style.display = 'none';
        createBtn.classList.add('btn-primary');
        createBtn.classList.remove('btn');
        savedBtn.classList.remove('btn-primary');
        savedBtn.classList.add('btn');
    } else {
        createTab.style.display = 'none';
        savedTab.style.display = 'block';
        createBtn.classList.remove('btn-primary');
        createBtn.classList.add('btn');
        savedBtn.classList.add('btn-primary');
        savedBtn.classList.remove('btn');
        
        // Refresh saved jobs
        loadSavedJobs();
    }
}

// Load and render templates
function loadTemplates() {
    const container = document.getElementById('templatesList');
    if (!container) return;
    
    container.innerHTML = jobTemplates.map(template => `
        <div class="template-card" onclick="selectTemplate('${template.id}')">
            <h4>${template.icon} ${template.title}</h4>
            <p>${template.description.substring(0, 120)}...</p>
            <div class="template-skills">
                ${template.required_skills.slice(0, 4).map(skill => 
                    `<span>${skill}</span>`
                ).join('')}
                ${template.required_skills.length > 4 ? 
                    `<span>+${template.required_skills.length - 4} more</span>` : ''}
            </div>
            <div style="margin-top: 1rem; font-size: 0.9rem; opacity: 0.9;">
                📊 ${template.experience_level.charAt(0).toUpperCase() + template.experience_level.slice(1)} Level
            </div>
        </div>
    `).join('');
}

// Select// Handle template selection
async function selectTemplate(templateId) {
    const template = jobTemplates.find(t => t.id === templateId);
    if (!template) return;
    
    console.log('Template selected:', template);
    
    // Use template directly and create job requirement (no confirmation)
    await createJobFromTemplate(template);
}

// Fill form from template
function fillFormFromTemplate(template) {
    document.getElementById('jobTitle').value = template.title;
    document.getElementById('jobDescription').value = template.description;
    document.getElementById('experienceLevel').value = template.experience_level;
    
    // Set skills
    skills = [...template.required_skills];
    renderSkills();
}

// Create job requirement from template directly
async function createJobFromTemplate(template) {
    try {
        showMessage('Creating job requirement from template...', 'loading');
        
        const data = {
            title: template.title,
            description: template.description,
            required_skills: template.required_skills,
            experience_level: template.experience_level
        };
        
        const response = await fetch('/api/v1/job-requirements', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        });
        
        if (!response.ok) {
            throw new Error('Failed to create job requirement');
        }
        
        const result = await response.json();
        
        console.log('Job requirement created from template:', result);
        
        // Set selected job
        selectedJobRequirementId = result.id;
        selectedJobRequirementTitle = result.title;
        
        // Move to next step immediately
        showMessage(` "${template.title}" ready! Upload CV to continue.`, 'success');
        continueToStep2();
        
    } catch (error) {
        console.error('Error creating job from template:', error);
        showMessage('Error: ' + error.message + '. Try customizing the template instead.', 'error');
    }
}

// Skills management
function addSkill(skill) {
    if (skill && !skills.includes(skill)) {
        skills.push(skill);
        renderSkills();
    }
}

function removeSkill(skill) {
    skills = skills.filter(s => s !== skill);
    renderSkills();
}

function renderSkills() {
    const container = document.getElementById('skillsTags');
    container.innerHTML = skills.map(skill => `
        <span class="skill-tag">
            ${skill}
            <span class="remove" onclick="removeSkill('${skill}')">&times;</span>
        </span>
    `).join('');
}

// Job requirements CRUD
async function handleJobRequirementSubmit(e) {
    e.preventDefault();
    
    const submitBtn = document.getElementById('createJobBtn');
    submitBtn.disabled = true;
    submitBtn.textContent = 'Creating...';
    
    try {
        const data = {
            title: document.getElementById('jobTitle').value,
            description: document.getElementById('jobDescription').value,
            required_skills: skills,
            experience_level: document.getElementById('experienceLevel').value || null
        };
        
        const response = await fetch('/api/v1/job-requirements', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        });
        
        if (!response.ok) {
            throw new Error('Failed to create job requirement');
        }
        
        const result = await response.json();
        
        console.log('Job requirement created:', result);
        
        // Set selected job
        selectedJobRequirementId = result.id;
        selectedJobRequirementTitle = result.title;
        
        // Show success message
        showMessage('Job requirement created successfully!', 'success');
        
        // Move to next step
        setTimeout(() => {
            continueToStep2();
        }, 1000);
        
    } catch (error) {
        console.error('Error creating job requirement:', error);
        showMessage('Error: ' + error.message, 'error');
        submitBtn.disabled = false;
        submitBtn.textContent = 'Create & Continue';
    }
}

async function loadSavedJobs() {
    try {
        const response = await fetch('/api/v1/job-requirements?active_only=true&limit=50');
        
        if (!response.ok) {
            throw new Error('Failed to load saved jobs');
        }
        
        const data = await response.json();
        savedJobs = data.items || [];
        
        renderSavedJobs();
        
    } catch (error) {
        console.error('Error loading saved jobs:', error);
        document.getElementById('savedJobsList').innerHTML = 
            '<p style="text-align: center; color: #f44336;">Failed to load saved jobs</p>';
    }
}

function renderSavedJobs() {
    const container = document.getElementById('savedJobsList');
    
    if (savedJobs.length === 0) {
        container.innerHTML = '<p style="text-align: center; color: #666;">No saved jobs yet. Create one!</p>';
        return;
    }
    
    container.innerHTML = savedJobs.map(job => `
        <div class="job-card" onclick="selectJob('${job.id}', '${escapeHtml(job.title)}')">
            <h4>${escapeHtml(job.title)}</h4>
            <p style="margin: 0.5rem 0; font-size: 0.9rem; color: #666;">
                ${escapeHtml(job.description.substring(0, 100))}${job.description.length > 100 ? '...' : ''}
            </p>
            <div class="skills">
                ${job.required_skills ? job.required_skills.slice(0, 5).map(s => 
                    `<span class="badge badge-success">${escapeHtml(s)}</span>`
                ).join('') : ''}
                ${job.required_skills && job.required_skills.length > 5 ? 
                    `<span class="badge">+${job.required_skills.length - 5} more</span>` : ''}
            </div>
        </div>
    `).join('');
}

function selectJob(jobId, jobTitle) {
    // Remove previous selection
    document.querySelectorAll('.job-card').forEach(card => {
        card.classList.remove('selected');
    });
    
    // Mark new selection
    event.currentTarget.classList.add('selected');
    
    selectedJobRequirementId = jobId;
    selectedJobRequirementTitle = jobTitle;
    
    // Enable continue button
    document.getElementById('selectJobBtn').disabled = false;
}

function continueToStep2() {
    if (!selectedJobRequirementId) {
        showMessage('Please select or create a job requirement first', 'error');
        return;
    }
    
    // Update job title display
    document.getElementById('selectedJobTitle').textContent = selectedJobRequirementTitle;
    
    // Move to step 2
    showStep(2);
}

// CV Upload and Evaluation
async function handleCVUpload(e) {
    e.preventDefault();
    
    const fileInput = document.getElementById('cvFile');
    const file = fileInput.files[0];
    
    if (!file) {
        showMessage('Please select a CV file', 'error');
        return;
    }
    
    const uploadBtn = document.getElementById('uploadCVBtn');
    uploadBtn.disabled = true;
    uploadBtn.textContent = 'Uploading...';
    
    try {
        // Step 1: Upload CV
        showMessage('Uploading CV...', 'loading');
        
        const formData = new FormData();
        formData.append('file', file);
        
        const uploadResponse = await fetch('/api/v1/upload/cv', {
            method: 'POST',
            body: formData
        });
        
        if (!uploadResponse.ok) {
            throw new Error('Failed to upload CV');
        }
        
        const uploadData = await uploadResponse.json();
        const cvDocumentId = uploadData.document_id;
        
        console.log('CV uploaded:', cvDocumentId);
        
        // Step 2: Evaluate with vector similarity
        showMessage('Evaluating CV...', 'loading');
        uploadBtn.textContent = 'Evaluating...';
        
        const evalResponse = await fetch('/api/v1/evaluate/vector', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                job_requirement_id: selectedJobRequirementId,
                cv_document_id: cvDocumentId
            })
        });
        
        if (!evalResponse.ok) {
            const errorData = await evalResponse.json();
            throw new Error(errorData.detail || 'Evaluation failed');
        }
        
        const evalData = await evalResponse.json();
        
        console.log('Evaluation complete:', evalData);
        
        // Display results
        displayResults(evalData);
        
        // Move to step 3
        showStep(3);
        
    } catch (error) {
        console.error('Error:', error);
        
        // Show detailed error message
        let errorMsg = error.message || 'Unknown error occurred';
        showMessage(`❌ ${errorMsg}. Please try again.`, 'error');
        
        // Reset button state
        uploadBtn.disabled = false;
        uploadBtn.textContent = 'Upload & Evaluate';
        
        // Clear file input to allow re-selection
        fileInput.value = '';
        document.getElementById('cvFileInfo').textContent = '';
    }
}

function displayResults(data) {
    console.log('📊 Displaying results:', data);
    
    // Recommendation banner
    const recommendation = data.recommendation || 'unknown';
    const recommendationTexts = {
        'strong_match': '🌟 Strong Match - Highly Recommended!',
        'good_match': ' Good Match - Recommended for Interview',
        'moderate_match': ' Moderate Match - Consider if Needed',
        'weak_match': '❌ Weak Match - Not Recommended',
        'poor_match': '❌ Poor Match - Not Suitable'
    };
    
    const banner = document.getElementById('recommendationBanner');
    banner.className = `recommendation-banner recommendation-${recommendation}`;
    banner.textContent = recommendationTexts[recommendation] || '❓ Unknown';
    
    // Overall similarity - with debug logging
    const similarity = (data.similarity_score || 0) * 100;
    console.log('📈 Similarity score:', data.similarity_score, '→', similarity + '%');
    document.getElementById('similarityScore').textContent = Math.round(similarity) + '%';
    
    // Skills match - with debug logging
    const skillsMatch = (data.skills_match_score || 0) * 100;
    console.log('🎯 Skills match:', data.skills_match_score, '→', skillsMatch + '%');
    document.getElementById('skillsMatchScore').textContent = Math.round(skillsMatch) + '%';
    
    // Matched skills
    const matchedSkills = data.matched_keywords || [];
    console.log(' Matched skills:', matchedSkills);
    const matchedList = document.getElementById('matchedSkillsList');
    if (matchedSkills.length > 0) {
        matchedList.innerHTML = matchedSkills.map(skill => 
            `<span class="badge badge-success">${escapeHtml(skill)}</span>`
        ).join(' ');
    } else {
        matchedList.innerHTML = '<p style="color: #999; font-style: italic;">No skills matched from the requirements</p>';
    }
    
    // Missing skills
    const missingSkills = data.missing_requirements || [];
    console.log('❌ Missing skills:', missingSkills);
    const missingList = document.getElementById('missingSkillsList');
    if (missingSkills.length > 0) {
        missingList.innerHTML = missingSkills.map(skill => 
            `<span class="badge badge-danger">${escapeHtml(skill)}</span>`
        ).join(' ');
    } else {
        missingList.innerHTML = '<p style="color: #4CAF50; font-weight: 500;">✓ All required skills found!</p>';
    }
    
    // Update processing time in header
    const processingTime = (data.processing_time_seconds || 0).toFixed(2);
    document.getElementById('processingTime').textContent = `⚡ ${processingTime}s`;
    
    // Generate AI analysis
    generateAIAnalysis(data, matchedSkills, missingSkills, similarity, skillsMatch);
}

function generateAIAnalysis(data, matchedSkills, missingSkills, similarity, skillsMatch) {
    console.log('🤖 Generating AI analysis...');
    
    // Simulate async analysis (in real scenario, this could call an LLM API)
    setTimeout(() => {
        const analysisContent = document.getElementById('analysisContent');
        const keyInsights = document.getElementById('keyInsights');
        const insightsList = document.getElementById('insightsList');
        const recommendationDetails = document.getElementById('recommendationDetails');
        const recommendationText = document.getElementById('recommendationText');
        
        // Generate detailed analysis text
        let analysis = generateDetailedAnalysis(data, matchedSkills, missingSkills, similarity, skillsMatch);
        analysisContent.innerHTML = `<p style="white-space: pre-line;">${analysis}</p>`;
        
        // Generate key insights
        let insights = generateKeyInsights(data, matchedSkills, missingSkills, similarity, skillsMatch);
        insightsList.innerHTML = insights.map(insight => `<li style="margin-bottom: 0.5rem;">${insight}</li>`).join('');
        keyInsights.style.display = 'block';
        
        // Generate recommendation details
        let recommendation = generateRecommendationDetails(data.recommendation, similarity, skillsMatch);
        recommendationText.textContent = recommendation;
        recommendationDetails.style.display = 'block';
        
    }, 800); // Simulated processing time
}

function generateDetailedAnalysis(data, matchedSkills, missingSkills, similarity, skillsMatch) {
    const rec = data.recommendation || 'unknown';
    
    let analysis = `Based on vector similarity analysis and skills matching, this candidate shows `;
    
    if (similarity >= 30) {
        analysis += `a reasonable alignment (${Math.round(similarity)}% similarity) with the job requirements. `;
    } else if (similarity >= 20) {
        analysis += `moderate alignment (${Math.round(similarity)}% similarity) with the job requirements. `;
    } else {
        analysis += `limited alignment (${Math.round(similarity)}% similarity) with the job requirements. `;
    }
    
    if (skillsMatch >= 70) {
        analysis += `The candidate demonstrates strong technical fit with ${Math.round(skillsMatch)}% of required skills present in their CV. `;
    } else if (skillsMatch >= 50) {
        analysis += `The candidate shows decent technical capability with ${Math.round(skillsMatch)}% of required skills documented. `;
    } else if (skillsMatch >= 30) {
        analysis += `The candidate has some relevant skills (${Math.round(skillsMatch)}%) but may need additional training or experience. `;
    } else {
        analysis += `The candidate shows limited skill match (${Math.round(skillsMatch)}%) with the position requirements. `;
    }
    
    // Skills breakdown
    if (matchedSkills.length > 0) {
        analysis += `\n\nStrengths: The candidate possesses ${matchedSkills.slice(0, 5).join(', ')}`;
        if (matchedSkills.length > 5) {
            analysis += ` and ${matchedSkills.length - 5} other relevant skills`;
        }
        analysis += `. `;
    }
    
    if (missingSkills.length > 0) {
        analysis += `\n\nGaps: Notable missing skills include ${missingSkills.slice(0, 3).join(', ')}`;
        if (missingSkills.length > 3) {
            analysis += ` among others`;
        }
        analysis += `. These gaps should be addressed through interview questions or considered for training needs.`;
    }
    
    return analysis;
}

function generateKeyInsights(data, matchedSkills, missingSkills, similarity, skillsMatch) {
    const insights = [];
    
    // Similarity insight
    if (similarity >= 30) {
        insights.push(`<strong>High semantic similarity:</strong> The CV content aligns well with job description language and requirements.`);
    } else if (similarity >= 20) {
        insights.push(`<strong>Moderate semantic match:</strong> Some alignment detected between CV and job requirements, but keywords may differ.`);
    } else {
        insights.push(`<strong>Low similarity score:</strong> This is common with vector matching - focus on skills match instead.`);
    }
    
    // Skills insight
    if (skillsMatch >= 70) {
        insights.push(`<strong>Excellent skills coverage:</strong> ${matchedSkills.length} out of ${matchedSkills.length + missingSkills.length} required skills found.`);
    } else if (skillsMatch >= 50) {
        insights.push(`<strong>Good skills foundation:</strong> Candidate has ${matchedSkills.length} key skills, with ${missingSkills.length} areas for development.`);
    } else {
        insights.push(`<strong>Limited skills match:</strong> Only ${matchedSkills.length} required skills detected. Consider if candidate can quickly learn missing skills.`);
    }
    
    // Experience insight
    if (data.experience_match_score && data.experience_match_score >= 0.7) {
        insights.push(`<strong>Experience level aligned:</strong> Candidate's experience appears to match the seniority requirements.`);
    }
    
    // Speed insight
    insights.push(`<strong>Fast & free:</strong> Vector-based analysis completed instantly at zero cost.`);
    
    // Next step insight
    if (data.recommendation === 'strong_match' || data.recommendation === 'good_match') {
        insights.push(`<strong>Recommended action:</strong> Proceed to interview stage and validate missing skills during technical discussion.`);
    } else if (data.recommendation === 'moderate_match') {
        insights.push(`<strong>Recommended action:</strong> Consider for backup pool or if willing to provide training on missing skills.`);
    } else {
        insights.push(`<strong>Recommended action:</strong> May not be best fit unless other factors (culture, potential) strongly compensate.`);
    }
    
    return insights;
}

function generateRecommendationDetails(recommendation, similarity, skillsMatch) {
    const weightedScore = (similarity * 0.3) + (skillsMatch * 0.7);
    
    switch(recommendation) {
        case 'strong_match':
            return `This candidate is a strong match (weighted score: ${Math.round(weightedScore)}%). Highly recommended to proceed with interview. The combination of good similarity and excellent skills coverage suggests this person can contribute effectively from day one.`;
        
        case 'good_match':
            return `This candidate is a good match (weighted score: ${Math.round(weightedScore)}%). Recommended for interview to validate skills and cultural fit. The candidate shows solid alignment with most requirements.`;
        
        case 'moderate_match':
            return `This candidate is a moderate match (weighted score: ${Math.round(weightedScore)}%). Consider interviewing if: (1) willing to provide training, (2) candidate shows strong learning ability, or (3) other candidates are limited. May require 3-6 months ramp-up time.`;
        
        case 'weak_match':
            return `This candidate is a weak match (weighted score: ${Math.round(weightedScore)}%). Not recommended unless: (1) urgent hiring need, (2) candidate has exceptional potential/attitude, or (3) willing to invest heavily in training. Expected ramp-up: 6+ months.`;
        
        default:
            return `Evaluation completed with weighted score of ${Math.round(weightedScore)}%. Review the skills breakdown and similarity scores to make an informed decision based on your specific hiring criteria.`;
    }
}

function startNewEvaluation() {
    // Reset form
    document.getElementById('jobRequirementForm').reset();
    document.getElementById('uploadCVForm').reset();
    skills = [];
    renderSkills();
    selectedJobRequirementId = null;
    selectedJobRequirementTitle = null;
    
    // Back to step 1
    showStep(1);
}

// Utility functions
function showMessage(message, type) {
    const statusDiv = document.getElementById('uploadStatus');
    if (statusDiv) {
        statusDiv.textContent = message;
        statusDiv.className = `status-message ${type}`;
    }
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

// Export for inline onclick handlers
window.showTab = showTab;
window.selectTemplate = selectTemplate;
window.continueToStep2 = continueToStep2;
window.backToStep = backToStep;
window.selectJob = selectJob;
window.removeSkill = removeSkill;
window.startNewEvaluation = startNewEvaluation;
