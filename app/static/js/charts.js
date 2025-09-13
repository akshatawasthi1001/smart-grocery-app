// Charts and visualization functionality

class NutritionCharts {
    constructor() {
        this.charts = new Map();
        this.defaultColors = {
            primary: '#22c55e',
            secondary: '#3b82f6',
            accent: '#f59e0b',
            danger: '#ef4444',
            purple: '#8b5cf6'
        };
    }

    // Create daily nutrition line chart
    createDailyNutritionChart(canvasId, data) {
        const ctx = document.getElementById(canvasId);
        if (!ctx) return null;

        // Destroy existing chart if it exists
        if (this.charts.has(canvasId)) {
            this.charts.get(canvasId).destroy();
        }

        const chart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.labels,
                datasets: [
                    {
                        label: 'Calories',
                        data: data.calories,
                        borderColor: this.defaultColors.danger,
                        backgroundColor: this.defaultColors.danger + '20',
                        fill: true,
                        tension: 0.4,
                        yAxisID: 'y'
                    },
                    {
                        label: 'Protein (g)',
                        data: data.protein,
                        borderColor: this.defaultColors.secondary,
                        backgroundColor: this.defaultColors.secondary + '20',
                        fill: false,
                        tension: 0.4,
                        yAxisID: 'y1'
                    },
                    {
                        label: 'Carbs (g)',
                        data: data.carbs,
                        borderColor: this.defaultColors.accent,
                        backgroundColor: this.defaultColors.accent + '20',
                        fill: false,
                        tension: 0.4,
                        yAxisID: 'y1'
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: {
                    mode: 'index',
                    intersect: false,
                },
                plugins: {
                    title: {
                        display: true,
                        text: 'Daily Nutrition Trends'
                    },
                    legend: {
                        position: 'top',
                    },
                    tooltip: {
                        callbacks: {
                            afterLabel: function(context) {
                                if (context.datasetIndex === 0) {
                                    return 'Daily goal: 2000 cal';
                                }
                                return '';
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        display: true,
                        title: {
                            display: true,
                            text: 'Date'
                        }
                    },
                    y: {
                        type: 'linear',
                        display: true,
                        position: 'left',
                        title: {
                            display: true,
                            text: 'Calories',
                            color: this.defaultColors.danger
                        },
                        grid: {
                            color: this.defaultColors.danger + '30'
                        }
                    },
                    y1: {
                        type: 'linear',
                        display: true,
                        position: 'right',
                        title: {
                            display: true,
                            text: 'Grams',
                            color: this.defaultColors.secondary
                        },
                        grid: {
                            drawOnChartArea: false,
                            color: this.defaultColors.secondary + '30'
                        },
                    }
                }
            }
        });

        this.charts.set(canvasId, chart);
        return chart;
    }

    // Create macro distribution pie chart
    createMacroDistributionChart(canvasId, data) {
        const ctx = document.getElementById(canvasId);
        if (!ctx) return null;

        // Destroy existing chart if it exists
        if (this.charts.has(canvasId)) {
            this.charts.get(canvasId).destroy();
        }

        // Calculate calories from macros
        const proteinCals = data.protein * 4;
        const fatCals = data.fat * 9;
        const carbCals = data.carbs * 4;
        const total = proteinCals + fatCals + carbCals;

        const chart = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: [
                    `Protein (${Math.round(proteinCals / total * 100)}%)`,
                    `Fat (${Math.round(fatCals / total * 100)}%)`,
                    `Carbs (${Math.round(carbCals / total * 100)}%)`
                ],
                datasets: [{
                    data: [proteinCals, fatCals, carbCals],
                    backgroundColor: [
                        this.defaultColors.secondary,
                        this.defaultColors.purple,
                        this.defaultColors.accent
                    ],
                    borderWidth: 2,
                    borderColor: '#ffffff'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: 'Macronutrient Distribution'
                    },
                    legend: {
                        position: 'bottom',
                        labels: {
                            padding: 20,
                            usePointStyle: true
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const label = context.label || '';
                                const value = Math.round(context.parsed);
                                return `${label}: ${value} calories`;
                            }
                        }
                    }
                },
                cutout: '60%'
            }
        });

        this.charts.set(canvasId, chart);
        return chart;
    }

    // Create daily cost bar chart
    createDailyCostChart(canvasId, data) {
        const ctx = document.getElementById(canvasId);
        if (!ctx) return null;

        // Destroy existing chart if it exists
        if (this.charts.has(canvasId)) {
            this.charts.get(canvasId).destroy();
        }

        const chart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.labels,
                datasets: [{
                    label: 'Daily Cost ($)',
                    data: data.costs,
                    backgroundColor: this.defaultColors.primary + 'CC',
                    borderColor: this.defaultColors.primary,
                    borderWidth: 1,
                    borderRadius: 4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: 'Daily Meal Costs'
                    },
                    legend: {
                        display: false
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return `Cost: $${context.parsed.y.toFixed(2)}`;
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        title: {
                            display: true,
                            text: 'Date'
                        }
                    },
                    y: {
                        beginAtZero: true,
                        title: {
                            display: true,
                            text: 'Cost ($)'
                        },
                        ticks: {
                            callback: function(value) {
                                return '$' + value.toFixed(2);
                            }
                        }
                    }
                }
            }
        });

        this.charts.set(canvasId, chart);
        return chart;
    }

    // Create weekly nutrition comparison chart
    createWeeklyComparisonChart(canvasId, currentWeek, previousWeek) {
        const ctx = document.getElementById(canvasId);
        if (!ctx) return null;

        if (this.charts.has(canvasId)) {
            this.charts.get(canvasId).destroy();
        }

        const chart = new Chart(ctx, {
            type: 'radar',
            data: {
                labels: ['Calories', 'Protein', 'Fat', 'Carbs', 'Fiber', 'Cost'],
                datasets: [{
                    label: 'This Week',
                    data: [
                        currentWeek.calories / 14000 * 100, // Normalize to percentage of weekly goal
                        currentWeek.protein / 1050 * 100,   // 150g * 7 days
                        currentWeek.fat / 490 * 100,        // 70g * 7 days  
                        currentWeek.carbs / 1750 * 100,     // 250g * 7 days
                        currentWeek.fiber / 175 * 100,      // 25g * 7 days
                        currentWeek.cost / 100 * 100        // $100 weekly budget
                    ],
                    backgroundColor: this.defaultColors.primary + '30',
                    borderColor: this.defaultColors.primary,
                    pointBackgroundColor: this.defaultColors.primary,
                    pointBorderColor: '#ffffff',
                    pointHoverBackgroundColor: '#ffffff',
                    pointHoverBorderColor: this.defaultColors.primary
                }, {
                    label: 'Last Week',
                    data: [
                        previousWeek.calories / 14000 * 100,
                        previousWeek.protein / 1050 * 100,
                        previousWeek.fat / 490 * 100,
                        previousWeek.carbs / 1750 * 100,
                        previousWeek.fiber / 175 * 100,
                        previousWeek.cost / 100 * 100
                    ],
                    backgroundColor: this.defaultColors.secondary + '20',
                    borderColor: this.defaultColors.secondary,
                    pointBackgroundColor: this.defaultColors.secondary,
                    pointBorderColor: '#ffffff',
                    pointHoverBackgroundColor: '#ffffff',
                    pointHoverBorderColor: this.defaultColors.secondary
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: 'Weekly Nutrition Comparison (% of Goals)'
                    },
                    legend: {
                        position: 'top'
                    }
                },
                scales: {
                    r: {
                        beginAtZero: true,
                        max: 120, // Allow for exceeding goals
                        ticks: {
                            callback: function(value) {
                                return value + '%';
                            }
                        }
                    }
                }
            }
        });

        this.charts.set(canvasId, chart);
        return chart;
    }

    // Create nutrition progress circles
    createProgressCircle(containerId, percentage, label, color = null) {
        const container = document.getElementById(containerId);
        if (!container) return;

        const actualColor = color || this.defaultColors.primary;
        const radius = 25;
        const circumference = 2 * Math.PI * radius;
        const strokeDashoffset = circumference - (percentage / 100) * circumference;

        container.innerHTML = `
            <div class="macro-circle">
                <svg width="60" height="60" viewBox="0 0 60 60">
                    <circle cx="30" cy="30" r="${radius}" fill="none" stroke="#e5e7eb" stroke-width="4"/>
                    <circle cx="30" cy="30" r="${radius}" fill="none" stroke="${actualColor}" stroke-width="4"
                            stroke-dasharray="${circumference}" stroke-dashoffset="${strokeDashoffset}"
                            class="transition-all duration-500 ease-in-out"/>
                </svg>
                <div class="percentage">${Math.round(percentage)}%</div>
            </div>
            <div class="text-xs text-center mt-1 font-medium">${label}</div>
        `;
    }

    // Refresh all charts (useful for responsive design)
    refreshAll() {
        this.charts.forEach(chart => {
            chart.resize();
        });
    }

    // Destroy all charts
    destroyAll() {
        this.charts.forEach(chart => {
            chart.destroy();
        });
        this.charts.clear();
    }
}

// Global charts instance
const nutritionCharts = new NutritionCharts();

// Make it available globally
window.nutritionCharts = nutritionCharts;

// Auto-refresh charts on window resize
window.refreshCharts = function() {
    nutritionCharts.refreshAll();
};

// Initialize charts when Chart.js is loaded
document.addEventListener('DOMContentLoaded', function() {
    if (typeof Chart !== 'undefined') {
        // Configure Chart.js defaults
        Chart.defaults.font.family = "'Inter', 'system-ui', sans-serif";
        Chart.defaults.color = '#6b7280';
        Chart.defaults.borderColor = '#e5e7eb';
        Chart.defaults.backgroundColor = '#f9fafb';

        // Auto-initialize charts based on page
        initializePageCharts();
    }
});

function initializePageCharts() {
    // This would be called from individual pages to initialize their specific charts
    // For example, on nutrition.html, it would call the appropriate chart creation methods
}

// Export for global use
window.NutritionCharts = NutritionCharts;
