#!/usr/bin/env python3
"""
Smart Grocery Suggestion App v3.0
Enhanced with Expiry Notifications, Meal Planning & Nutrition Tracking
"""

from app import create_app
import os

if __name__ == '__main__':
    app = create_app()
    port = int(os.environ.get('PORT', 5000))

    print("=" * 60)
    print("🎉 Smart Grocery App v3.0 - Enhanced Edition")
    print("📱 Open: http://localhost:5000")
    print("✨ New Features:")
    print("   • Expiry Date Notifications")
    print("   • Meal Planning & Calendar")
    print("   • Nutrition & Cost Tracking")
    print("=" * 60)

    app.run(host='0.0.0.0', port=port, debug=True)
