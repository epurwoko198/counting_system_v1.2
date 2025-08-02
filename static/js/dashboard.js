// Dashboard JavaScript for Velodrome Monitoring System

class VelodromeDashboard {
    constructor() {
        this.updateInterval = 5000; // 5 seconds
        this.chartUpdateInterval = 30000; // 30 seconds
        this.isUpdating = false;
        this.charts = {};
        
        this.init();
    }
    
    init() {
        console.log('Initializing Velodrome Dashboard...');
        
        if (typeof Chart !== 'undefined') {
            this.initCharts();
            this.startChartUpdates();
        }
        
        this.startLiveUpdates();
        this.setupEventListeners();
        
        console.log('Dashboard initialized successfully');
    }
    
    initCharts() {
        // Daily statistics chart
        const dailyStatsCtx = document.getElementById('dailyStatsChart');
        if (dailyStatsCtx) {
            this.charts.dailyStats = new Chart(dailyStatsCtx, {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [
                        {
                            label: 'Persons',
                            data: [],
                            borderColor: 'rgb(13, 202, 240)',
                            backgroundColor: 'rgba(13, 202, 240, 0.1)',
                            tension: 0.4
                        },
                        {
                            label: 'Vehicles',
                            data: [],
                            borderColor: 'rgb(255, 193, 7)',
                            backgroundColor: 'rgba(255, 193, 7, 0.1)',
                            tension: 0.4
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        title: {
                            display: true,
                            text: 'Daily Detection Trends (Last 7 Days)',
                            color: '#fff'
                        },
                        legend: {
                            labels: {
                                color: '#fff'
                            }
                        }
                    },
                    scales: {
                        x: {
                            ticks: {
                                color: '#fff'
                            },
                            grid: {
                                color: 'rgba(255, 255, 255, 0.1)'
                            }
                        },
                        y: {
                            ticks: {
                                color: '#fff'
                            },
                            grid: {
                                color: 'rgba(255, 255, 255, 0.1)'
                            }
                        }
                    }
                }
            });
        }
        
        // Detection type distribution
        const detectionTypeCtx = document.getElementById('detectionTypeChart');
        if (detectionTypeCtx) {
            this.charts.detectionType = new Chart(detectionTypeCtx, {
                type: 'doughnut',
                data: {
                    labels: ['Persons', 'Cars', 'Motorcycles'],
                    datasets: [{
                        data: [0, 0, 0],
                        backgroundColor: [
                            'rgb(13, 202, 240)',
                            'rgb(25, 135, 84)',
                            'rgb(13, 110, 253)'
                        ],
                        borderWidth: 2,
                        borderColor: '#212529'
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        title: {
                            display: true,
                            text: 'Today\'s Detection Distribution',
                            color: '#fff'
                        },
                        legend: {
                            position: 'bottom',
                            labels: {
                                color: '#fff',
                                padding: 20
                            }
                        }
                    }
                }
            });
        }
    }
    
    startLiveUpdates() {
        // Update detection data immediately
        this.updateDetectionData();
        
        // Set up interval for live updates
        setInterval(() => {
            if (!this.isUpdating) {
                this.updateDetectionData();
            }
        }, this.updateInterval);
        
        console.log('Live updates started');
    }
    
    startChartUpdates() {
        // Update charts immediately
        this.updateCharts();
        
        // Set up interval for chart updates
        setInterval(() => {
            this.updateCharts();
        }, this.chartUpdateInterval);
        
        console.log('Chart updates started');
    }
    
    async updateDetectionData() {
        if (this.isUpdating) return;
        
        this.isUpdating = true;
        
        try {
            const response = await fetch('/api/detection_data');
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const data = await response.json();
            this.updateRecentDetections(data);
            this.updateLiveIndicator(true);
            
        } catch (error) {
            console.error('Error updating detection data:', error);
            this.updateLiveIndicator(false);
            this.showError('Failed to update detection data');
        }
        
        this.isUpdating = false;
    }
    
    async updateCharts() {
        try {
            const response = await fetch('/api/daily_stats');
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const data = await response.json();
            this.updateDailyStatsChart(data);
            
        } catch (error) {
            console.error('Error updating charts:', error);
        }
    }
    
    updateRecentDetections(detections) {
        const timeline = document.getElementById('detectionTimeline');
        if (!timeline) return;
        
        // Clear existing content
        timeline.innerHTML = '';
        
        if (detections.length === 0) {
            timeline.innerHTML = `
                <div class="empty-state">
                    <i class="fas fa-search"></i>
                    <h5>No Recent Detections</h5>
                    <p class="text-muted">Waiting for detection events...</p>
                </div>
            `;
            return;
        }
        
        // Add recent detections (limit to 10 most recent)
        detections.slice(0, 10).forEach(detection => {
            const timelineItem = this.createTimelineItem(detection);
            timeline.appendChild(timelineItem);
        });
        
        // Update statistics
        this.updateStatistics(detections);
    }
    
    createTimelineItem(detection) {
        const item = document.createElement('div');
        item.className = `timeline-item ${detection.type}`;
        
        const timestamp = new Date(detection.timestamp);
        const timeString = timestamp.toLocaleTimeString();
        
        let detailsHtml = '';
        if (detection.type === 'person') {
            detailsHtml = `
                <div class="mt-1">
                    ${detection.gender ? `<span class="badge bg-secondary gender-${detection.gender}">${detection.gender}</span>` : ''}
                    ${detection.direction ? `<span class="badge direction-${detection.direction}">${detection.direction}</span>` : ''}
                </div>
            `;
        } else if (detection.type === 'car' || detection.type === 'motorcycle') {
            detailsHtml = `
                <div class="mt-1">
                    <span class="badge bg-primary">${detection.vehicle_type || detection.type}</span>
                    ${detection.license_plate ? `<span class="badge bg-success">${detection.license_plate}</span>` : ''}
                </div>
            `;
        }
        
        item.innerHTML = `
            <div class="d-flex justify-content-between align-items-start">
                <div>
                    <h6 class="mb-1">
                        <span class="detection-status ${detection.type}"></span>
                        ${this.capitalizeFirst(detection.type)} Detection
                    </h6>
                    <small class="text-muted">Camera: ${detection.camera_id}</small>
                    ${detailsHtml}
                </div>
                <small class="text-muted">${timeString}</small>
            </div>
        `;
        
        return item;
    }
    
    updateStatistics(detections) {
        const today = new Date().toDateString();
        const todayDetections = detections.filter(d => 
            new Date(d.timestamp).toDateString() === today
        );
        
        // Update stat cards
        const personCount = todayDetections.filter(d => d.type === 'person').length;
        const vehicleCount = todayDetections.filter(d => 
            d.type === 'car' || d.type === 'motorcycle'
        ).length;
        const personsIn = todayDetections.filter(d => 
            d.type === 'person' && d.direction === 'in'
        ).length;
        const personsOut = todayDetections.filter(d => 
            d.type === 'person' && d.direction === 'out'
        ).length;
        
        this.updateStatCard('totalPersons', personCount);
        this.updateStatCard('totalVehicles', vehicleCount);
        this.updateStatCard('personsIn', personsIn);
        this.updateStatCard('personsOut', personsOut);
        
        // Update detection type chart
        if (this.charts.detectionType) {
            const carCount = todayDetections.filter(d => d.vehicle_type === 'car').length;
            const motorcycleCount = todayDetections.filter(d => d.vehicle_type === 'motorcycle').length;
            
            this.charts.detectionType.data.datasets[0].data = [
                personCount, carCount, motorcycleCount
            ];
            this.charts.detectionType.update('none');
        }
    }
    
    updateDailyStatsChart(data) {
        if (!this.charts.dailyStats) return;
        
        const labels = data.map(d => {
            const date = new Date(d.date);
            return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
        }).reverse();
        
        const personData = data.map(d => d.persons).reverse();
        const vehicleData = data.map(d => d.vehicles).reverse();
        
        this.charts.dailyStats.data.labels = labels;
        this.charts.dailyStats.data.datasets[0].data = personData;
        this.charts.dailyStats.data.datasets[1].data = vehicleData;
        this.charts.dailyStats.update('none');
    }
    
    updateStatCard(cardId, value) {
        const element = document.getElementById(cardId);
        if (element) {
            element.textContent = value.toLocaleString();
        }
    }
    
    updateLiveIndicator(isConnected) {
        const indicators = document.querySelectorAll('.live-indicator');
        indicators.forEach(indicator => {
            if (isConnected) {
                indicator.style.color = 'var(--bs-success)';
                indicator.title = 'Live - Connected';
            } else {
                indicator.style.color = 'var(--bs-danger)';
                indicator.title = 'Disconnected';
            }
        });
    }
    
    showError(message) {
        // Create toast notification for errors
        const toast = document.createElement('div');
        toast.className = 'toast align-items-center text-bg-danger border-0';
        toast.setAttribute('role', 'alert');
        toast.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">
                    <i class="fas fa-exclamation-triangle me-2"></i>
                    ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        `;
        
        // Add to toast container or create one
        let toastContainer = document.getElementById('toastContainer');
        if (!toastContainer) {
            toastContainer = document.createElement('div');
            toastContainer.id = 'toastContainer';
            toastContainer.className = 'toast-container position-fixed top-0 end-0 p-3';
            document.body.appendChild(toastContainer);
        }
        
        toastContainer.appendChild(toast);
        
        // Show toast
        const bsToast = new bootstrap.Toast(toast);
        bsToast.show();
        
        // Remove from DOM after hiding
        toast.addEventListener('hidden.bs.toast', () => {
            toast.remove();
        });
    }
    
    setupEventListeners() {
        // Export functionality
        const exportBtn = document.getElementById('exportData');
        if (exportBtn) {
            exportBtn.addEventListener('click', () => {
                this.exportData();
            });
        }
        
        // Refresh button
        const refreshBtn = document.getElementById('refreshData');
        if (refreshBtn) {
            refreshBtn.addEventListener('click', () => {
                this.updateDetectionData();
                this.updateCharts();
            });
        }
        
        // Filter functionality for reports page
        const filterForm = document.getElementById('filterForm');
        if (filterForm) {
            filterForm.addEventListener('submit', (e) => {
                e.preventDefault();
                this.applyFilters();
            });
        }
    }
    
    async exportData() {
        try {
            const startDate = document.getElementById('startDate')?.value || new Date().toISOString().split('T')[0];
            const endDate = document.getElementById('endDate')?.value || new Date().toISOString().split('T')[0];
            
            const url = `/export/csv?start_date=${startDate}&end_date=${endDate}`;
            window.open(url, '_blank');
            
        } catch (error) {
            console.error('Error exporting data:', error);
            this.showError('Failed to export data');
        }
    }
    
    applyFilters() {
        const startDate = document.getElementById('startDate')?.value;
        const endDate = document.getElementById('endDate')?.value;
        
        if (startDate || endDate) {
            const params = new URLSearchParams();
            if (startDate) params.append('start_date', startDate);
            if (endDate) params.append('end_date', endDate);
            
            window.location.href = `/reports?${params.toString()}`;
        }
    }
    
    capitalizeFirst(str) {
        return str.charAt(0).toUpperCase() + str.slice(1);
    }
    
    formatTimestamp(timestamp) {
        const date = new Date(timestamp);
        return date.toLocaleString();
    }
    
    // Utility method for handling loading states
    showLoading(elementId) {
        const element = document.getElementById(elementId);
        if (element) {
            element.innerHTML = '<div class="loading-spinner"></div> Loading...';
        }
    }
    
    hideLoading(elementId, content = '') {
        const element = document.getElementById(elementId);
        if (element) {
            element.innerHTML = content;
        }
    }
}

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    if (document.body.classList.contains('dashboard-page')) {
        window.velodromeDashboard = new VelodromeDashboard();
    }
});

// Utility functions for other pages
function confirmDelete(message = 'Are you sure you want to delete this item?') {
    return confirm(message);
}

function showAlert(message, type = 'info') {
    const alertContainer = document.getElementById('alertContainer');
    if (alertContainer) {
        const alert = document.createElement('div');
        alert.className = `alert alert-${type} alert-dismissible fade show`;
        alert.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        alertContainer.appendChild(alert);
        
        // Auto dismiss after 5 seconds
        setTimeout(() => {
            if (alert.parentNode) {
                alert.remove();
            }
        }, 5000);
    }
}

// Form validation helpers
function validateEmail(email) {
    const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return re.test(email);
}

function validateForm(formId) {
    const form = document.getElementById(formId);
    if (!form) return false;
    
    const inputs = form.querySelectorAll('input[required], textarea[required], select[required]');
    let isValid = true;
    
    inputs.forEach(input => {
        if (!input.value.trim()) {
            input.classList.add('is-invalid');
            isValid = false;
        } else {
            input.classList.remove('is-invalid');
            input.classList.add('is-valid');
        }
        
        // Special validation for email fields
        if (input.type === 'email' && input.value && !validateEmail(input.value)) {
            input.classList.add('is-invalid');
            isValid = false;
        }
    });
    
    return isValid;
}
