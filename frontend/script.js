document.addEventListener('DOMContentLoaded', () => {
    // === Theme Toggle Logic ===
    const themeBtn = document.getElementById('theme-toggle');
    const sunIcon = document.getElementById('icon-sun');
    const moonIcon = document.getElementById('icon-moon');
    const htmlEl = document.documentElement;

    // Load saved theme or prefer dark
    const savedTheme = localStorage.getItem('theme') || 'dark';
    htmlEl.setAttribute('data-theme', savedTheme);
    updateThemeIcons(savedTheme);

    themeBtn.addEventListener('click', () => {
        const currentTheme = htmlEl.getAttribute('data-theme');
        const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
        htmlEl.setAttribute('data-theme', newTheme);
        localStorage.setItem('theme', newTheme);
        updateThemeIcons(newTheme);
    });

    function updateThemeIcons(theme) {
        if (theme === 'dark') {
            sunIcon.classList.remove('hidden');
            moonIcon.classList.add('hidden');
        } else {
            sunIcon.classList.add('hidden');
            moonIcon.classList.remove('hidden');
        }
    }

    // === Calculation Logic ===
    const calcBtn = document.getElementById('calculate-btn');
    const refIdsInput = document.getElementById('ref-ids');
    const loader = document.querySelector('.loader');
    const btnText = document.querySelector('.btn-text');
    const progressIndicator = document.getElementById('progress-indicator');
    
    const resultsSection = document.getElementById('results-section');
    const resultsBody = document.getElementById('results-body');
    const grandTotalAmount = document.getElementById('grand-total-amount');

    calcBtn.addEventListener('click', async () => {
        // Grab values and clean up
        const rawInput = refIdsInput.value;
        const refIds = rawInput.split('\n')
                               .map(id => id.trim())
                               .filter(id => id.length > 0);
        
        if (refIds.length === 0) {
            alert('Please enter at least one reference ID.');
            return;
        }

        // Validate lengths
        const invalidIds = refIds.filter(id => id.length !== 14 && !id.startsWith('14'));
        if (invalidIds.length > 0 && !confirm(`Some IDs do not look like 14 digits (${invalidIds.join(', ')}). Proceed anyway?`)) {
            return;
        }

        // Toggle UI State
        setLoadingState(true);
        resultsBody.innerHTML = '';
        grandTotalAmount.textContent = 'Rs. 0';
        resultsSection.classList.remove('hidden');

        try {
            // Call Backend Proxy
            // Note: Make sure the Python backend is running on port 5000
            const response = await fetch('http://localhost:5000/api/bills/calculate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ ref_ids: refIds })
            });

            if (!response.ok) {
                throw new Error(`Server returned status: ${response.status}`);
            }

            const data = await response.json();
            
            // Render Results
            renderResults(data.results);
            
        } catch (error) {
            console.error('API Request failed:', error);
            resultsBody.innerHTML = `
                <tr class="row-error">
                    <td colspan="4" style="text-align: center;">Error connecting to the proxy server. Ensure the backend is running.</td>
                </tr>
            `;
        } finally {
            setLoadingState(false);
        }
    });

    function setLoadingState(isLoading) {
        calcBtn.disabled = isLoading;
        if (isLoading) {
            loader.classList.remove('hidden');
            btnText.classList.add('hidden');
            progressIndicator.classList.remove('hidden');
        } else {
            loader.classList.add('hidden');
            btnText.classList.remove('hidden');
            progressIndicator.classList.add('hidden');
        }
    }

    function renderResults(results) {
        resultsBody.innerHTML = '';
        let total = 0;

        results.forEach(item => {
            const tr = document.createElement('tr');
            
            // Formatting amounts
            let formattedAmount = item.amount;
            if (typeof item.amount === 'number') {
                formattedAmount = item.amount.toLocaleString();
                total += item.amount;
            }

            // Determine row status styling
            tr.className = item.status === 'success' ? 'row-success' : 'row-error';
            
            // Construct row
            tr.innerHTML = `
                <td><strong>${item.ref_id}</strong></td>
                <td>${item.name}</td>
                <td class="amount-col"><span class="amount-val">${formattedAmount}</span></td>
                <td><span class="status">${item.status === 'success' ? 'Success' : 'Failed'}</span></td>
            `;
            resultsBody.appendChild(tr);
        });

        // Update Grand Total
        grandTotalAmount.textContent = `Rs. ${total.toLocaleString()}`;

        // Scroll to results slightly
        resultsSection.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
});
