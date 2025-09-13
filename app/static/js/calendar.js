// Calendar functionality for meal planning

class MealPlannerCalendar {
    constructor(containerId) {
        this.container = document.getElementById(containerId);
        this.currentDate = new Date();
        this.selectedDate = null;
        this.meals = new Map();

        this.init();
    }

    init() {
        this.render();
        this.loadMeals();
    }

    render() {
        const today = new Date();
        const year = this.currentDate.getFullYear();
        const month = this.currentDate.getMonth();

        // Calculate first day of month and number of days
        const firstDay = new Date(year, month, 1);
        const lastDay = new Date(year, month + 1, 0);
        const daysInMonth = lastDay.getDate();
        const startingDayOfWeek = firstDay.getDay();

        let html = `
            <div class="calendar-header flex justify-between items-center mb-4">
                <button onclick="mealCalendar.previousMonth()" class="p-2 hover:bg-gray-100 rounded">
                    <svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7"></path>
                    </svg>
                </button>
                <h3 class="text-lg font-semibold">
                    ${firstDay.toLocaleString('default', { month: 'long', year: 'numeric' })}
                </h3>
                <button onclick="mealCalendar.nextMonth()" class="p-2 hover:bg-gray-100 rounded">
                    <svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"></path>
                    </svg>
                </button>
            </div>

            <div class="calendar-grid grid grid-cols-7 gap-1 mb-4">
                <div class="calendar-day-header text-center py-2 font-medium text-gray-500">Sun</div>
                <div class="calendar-day-header text-center py-2 font-medium text-gray-500">Mon</div>
                <div class="calendar-day-header text-center py-2 font-medium text-gray-500">Tue</div>
                <div class="calendar-day-header text-center py-2 font-medium text-gray-500">Wed</div>
                <div class="calendar-day-header text-center py-2 font-medium text-gray-500">Thu</div>
                <div class="calendar-day-header text-center py-2 font-medium text-gray-500">Fri</div>
                <div class="calendar-day-header text-center py-2 font-medium text-gray-500">Sat</div>
        `;

        // Add empty cells for days before month starts
        for (let i = 0; i < startingDayOfWeek; i++) {
            html += '<div class="calendar-day empty"></div>';
        }

        // Add days of the month
        for (let day = 1; day <= daysInMonth; day++) {
            const currentDay = new Date(year, month, day);
            const isToday = this.isSameDay(currentDay, today);
            const isSelected = this.selectedDate && this.isSameDay(currentDay, this.selectedDate);
            const dayMeals = this.getMealsForDay(currentDay);

            html += `
                <div class="calendar-day ${isToday ? 'bg-primary-100 border-primary-300' : 'bg-white border-gray-200'} 
                           ${isSelected ? 'ring-2 ring-primary-500' : ''} 
                           ${dayMeals.length > 0 ? 'has-meals' : ''} 
                           border rounded-lg p-2 cursor-pointer hover:bg-gray-50"
                     onclick="mealCalendar.selectDay(new Date(${year}, ${month}, ${day}))">
                    <div class="day-number font-medium text-sm mb-1">${day}</div>
                    <div class="meals-preview">
                        ${this.renderMealDots(dayMeals)}
                    </div>
                </div>
            `;
        }

        html += '</div>';

        // Add meal details for selected day
        if (this.selectedDate) {
            const selectedMeals = this.getMealsForDay(this.selectedDate);
            html += this.renderSelectedDayDetails(selectedMeals);
        }

        this.container.innerHTML = html;
    }

    renderMealDots(meals) {
        const mealTypes = ['breakfast', 'lunch', 'dinner', 'snack'];
        let dots = '';

        mealTypes.forEach(type => {
            const hasMeal = meals.some(meal => meal.meal_type === type);
            if (hasMeal) {
                dots += `<div class="meal-dot ${type} inline-block"></div>`;
            }
        });

        return dots;
    }

    renderSelectedDayDetails(meals) {
        if (meals.length === 0) {
            return `
                <div class="selected-day-details mt-6 p-4 bg-gray-50 rounded-lg">
                    <h4 class="font-semibold mb-2">${this.selectedDate.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' })}</h4>
                    <p class="text-gray-500 text-sm">No meals planned for this day</p>
                    <button onclick="showAddMealModal('${this.selectedDate.toISOString().split('T')[0]}')" 
                            class="mt-2 bg-primary-600 text-white px-3 py-1 rounded text-sm hover:bg-primary-700">
                        Add Meal
                    </button>
                </div>
            `;
        }

        let html = `
            <div class="selected-day-details mt-6 p-4 bg-white border border-gray-200 rounded-lg">
                <div class="flex justify-between items-center mb-3">
                    <h4 class="font-semibold">${this.selectedDate.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' })}</h4>
                    <button onclick="showAddMealModal('${this.selectedDate.toISOString().split('T')[0]}')" 
                            class="bg-primary-600 text-white px-3 py-1 rounded text-sm hover:bg-primary-700">
                        Add Meal
                    </button>
                </div>
                <div class="space-y-2">
        `;

        meals.forEach(meal => {
            html += `
                <div class="meal-item flex justify-between items-center p-2 bg-gray-50 rounded">
                    <div class="flex items-center space-x-3">
                        <span class="meal-type-badge meal-type-${meal.meal_type}">${meal.meal_type}</span>
                        <span class="font-medium">${meal.recipe_name}</span>
                        ${meal.estimated_cost ? `<span class="text-sm text-green-600">$${meal.estimated_cost.toFixed(2)}</span>` : ''}
                    </div>
                    <div class="flex space-x-2">
                        <button onclick="editMeal(${meal.id})" class="text-blue-600 hover:text-blue-800 text-sm">Edit</button>
                        <button onclick="deleteMeal(${meal.id})" class="text-red-600 hover:text-red-800 text-sm">Delete</button>
                    </div>
                </div>
            `;
        });

        html += `
                </div>
            </div>
        `;

        return html;
    }

    previousMonth() {
        this.currentDate.setMonth(this.currentDate.getMonth() - 1);
        this.render();
        this.loadMeals();
    }

    nextMonth() {
        this.currentDate.setMonth(this.currentDate.getMonth() + 1);
        this.render();
        this.loadMeals();
    }

    selectDay(date) {
        this.selectedDate = date;
        this.render();
    }

    async loadMeals() {
        try {
            const year = this.currentDate.getFullYear();
            const month = this.currentDate.getMonth();
            const startDate = new Date(year, month, 1).toISOString().split('T')[0];
            const endDate = new Date(year, month + 1, 0).toISOString().split('T')[0];

            const response = await API.get(`/api/meal-plans?start_date=${startDate}&end_date=${endDate}`);

            this.meals.clear();
            response.forEach(meal => {
                const date = meal.planned_date;
                if (!this.meals.has(date)) {
                    this.meals.set(date, []);
                }
                this.meals.get(date).push(meal);
            });

            this.render();
        } catch (error) {
            console.error('Error loading meals:', error);
            Utils.showMessage('Error loading meal plans', 'error');
        }
    }

    getMealsForDay(date) {
        const dateStr = date.toISOString().split('T')[0];
        return this.meals.get(dateStr) || [];
    }

    isSameDay(date1, date2) {
        return date1.getFullYear() === date2.getFullYear() &&
               date1.getMonth() === date2.getMonth() &&
               date1.getDate() === date2.getDate();
    }

    addMeal(mealData) {
        const dateStr = mealData.planned_date;
        if (!this.meals.has(dateStr)) {
            this.meals.set(dateStr, []);
        }
        this.meals.get(dateStr).push(mealData);
        this.render();
    }

    removeMeal(mealId) {
        this.meals.forEach((dayMeals, date) => {
            const index = dayMeals.findIndex(meal => meal.id === mealId);
            if (index !== -1) {
                dayMeals.splice(index, 1);
            }
        });
        this.render();
    }
}

// Global calendar instance
let mealCalendar;

// Initialize calendar when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    const calendarContainer = document.getElementById('mealPlannerCalendar');
    if (calendarContainer) {
        mealCalendar = new MealPlannerCalendar('mealPlannerCalendar');
    }
});

// Helper functions for meal modal (to be implemented)
function showAddMealModal(date) {
    // This would show a modal for adding meals
    // For now, we'll use the quick add form and set the date
    const dateInput = document.getElementById('mealDate');
    if (dateInput) {
        dateInput.value = date;
        dateInput.scrollIntoView({ behavior: 'smooth' });
        dateInput.focus();
    } else {
        Utils.showMessage('Please use the Quick Add form below to add meals', 'info');
    }
}

// Export for global use
window.MealPlannerCalendar = MealPlannerCalendar;
