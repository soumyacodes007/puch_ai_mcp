#!/usr/bin/env python3
"""
Demo script for Coding Roast & Progress Tracker MCP Server
This script demonstrates the roasting and tracking functionality.
"""

import asyncio
from coding_roast_engine import (
    LeetCodeScraper,
    CodeforcesScraper,
    ContestTracker,
    GeminiRoaster,
    ProgressVisualizer
)

# Test usernames (you can replace with real ones)
TEST_LEETCODE_USER = "testuser"  # Replace with a real LeetCode username
TEST_CODEFORCES_USER = "tourist"  # Famous competitive programmer

async def demo_leetcode_scraping():
    """Demo LeetCode profile scraping"""
    print("🔍 DEMO: LeetCode Profile Scraping")
    print("=" * 50)
    
    scraper = LeetCodeScraper()
    
    try:
        profile = await scraper.get_user_profile(TEST_LEETCODE_USER)
        if profile:
            submit_stats = profile.get("submitStats", {})
            ac_stats = submit_stats.get("acSubmissionNum", [])
            
            easy = next((s["count"] for s in ac_stats if s["difficulty"] == "Easy"), 0)
            medium = next((s["count"] for s in ac_stats if s["difficulty"] == "Medium"), 0)
            hard = next((s["count"] for s in ac_stats if s["difficulty"] == "Hard"), 0)
            
            print(f"✅ Profile found for {TEST_LEETCODE_USER}")
            print(f"   Easy: {easy}, Medium: {medium}, Hard: {hard}")
            print(f"   Total: {easy + medium + hard}")
        else:
            print(f"❌ Profile not found for {TEST_LEETCODE_USER}")
            print("   (This is expected if using a test username)")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    print()

async def demo_codeforces_scraping():
    """Demo Codeforces profile scraping"""
    print("🔍 DEMO: Codeforces Profile Scraping")
    print("=" * 50)
    
    scraper = CodeforcesScraper()
    
    try:
        user_info = await scraper.get_user_info(TEST_CODEFORCES_USER)
        if user_info:
            print(f"✅ Profile found for {TEST_CODEFORCES_USER}")
            print(f"   Rating: {user_info.get('rating', 0)}")
            print(f"   Max Rating: {user_info.get('maxRating', 0)}")
            print(f"   Rank: {user_info.get('rank', 'unrated')}")
            
            # Get rating history
            rating_history = await scraper.get_user_rating(TEST_CODEFORCES_USER)
            print(f"   Contests: {len(rating_history)}")
        else:
            print(f"❌ Profile not found for {TEST_CODEFORCES_USER}")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    print()

async def demo_contest_tracking():
    """Demo contest tracking"""
    print("🏆 DEMO: Contest Tracking")
    print("=" * 50)
    
    tracker = ContestTracker()
    
    try:
        contests = await tracker.get_upcoming_contests()
        print(f"✅ Found {len(contests)} upcoming contests")
        
        for i, contest in enumerate(contests[:3], 1):  # Show first 3
            print(f"{i}. {contest.get('name', 'Unknown')}")
            print(f"   Platform: {contest.get('platform', 'Unknown')}")
            print(f"   Start: {contest.get('startTime', 'Unknown')}")
            print()
    except Exception as e:
        print(f"❌ Error: {e}")
    
    print()

async def demo_ai_roasting():
    """Demo AI roasting functionality"""
    print("🤖 DEMO: AI Roasting")
    print("=" * 50)
    
    roaster = GeminiRoaster("test_key")  # Will use placeholder
    
    # Mock profile data for demo
    mock_leetcode_profile = {
        "submitStats": {
            "acSubmissionNum": [
                {"difficulty": "Easy", "count": 50},
                {"difficulty": "Medium", "count": 20},
                {"difficulty": "Hard", "count": 5}
            ],
            "totalSubmissionNum": [
                {"difficulty": "Easy", "submissions": 80},
                {"difficulty": "Medium", "submissions": 60},
                {"difficulty": "Hard", "submissions": 25}
            ]
        },
        "profile": {
            "ranking": 150000
        }
    }
    
    roast = await roaster.roast_leetcode_profile(mock_leetcode_profile)
    print("🔥 Sample LeetCode Roast:")
    print(roast)
    print()

async def demo_visualization():
    """Demo chart creation"""
    print("📊 DEMO: Progress Visualization")
    print("=" * 50)
    
    visualizer = ProgressVisualizer()
    
    # Create sample problem distribution chart
    problem_stats = {"Easy": 50, "Medium": 30, "Hard": 10}
    chart_data = visualizer.create_problem_distribution_chart(problem_stats)
    
    if chart_data:
        print("✅ Problem distribution chart created successfully")
        print(f"   Chart data length: {len(chart_data)} characters")
    else:
        print("❌ Chart creation failed")
    
    # Create sample rating chart
    import time
    from datetime import datetime, timedelta
    
    sample_rating_history = []
    base_time = datetime.now() - timedelta(days=365)
    base_rating = 1200
    
    for i in range(20):  # 20 contests over a year
        contest_time = base_time + timedelta(days=i*18)
        rating_change = (-50 + i * 10) if i < 10 else (50 - (i-10) * 5)
        base_rating += rating_change
        
        sample_rating_history.append({
            "ratingUpdateTimeSeconds": int(contest_time.timestamp()),
            "newRating": max(800, base_rating)  # Don't go below 800
        })
    
    rating_chart_data = visualizer.create_rating_chart(sample_rating_history, "Codeforces")
    
    if rating_chart_data:
        print("✅ Rating progress chart created successfully")
        print(f"   Chart data length: {len(rating_chart_data)} characters")
    else:
        print("❌ Rating chart creation failed")
    
    print()

async def demo_api_status():
    """Demo API configuration status"""
    print("🔧 DEMO: API Configuration Status")
    print("=" * 50)
    
    import os
    from dotenv import load_dotenv
    load_dotenv()
    
    gemini_key = os.environ.get("GEMINI_API_KEY")
    
    print("API Configuration:")
    print(f"✅ Gemini AI: {'Configured' if gemini_key and gemini_key != 'your_gemini_api_key_here' else 'Not configured'}")
    print(f"✅ LeetCode Scraping: Always available (no API key needed)")
    print(f"✅ Codeforces API: Always available (public API)")
    print(f"✅ Contest Tracking: Always available")
    print(f"✅ Chart Generation: Always available (matplotlib)")
    print()
    
    if not gemini_key or gemini_key == "your_gemini_api_key_here":
        print("💡 To enable AI roasting:")
        print("   1. Get Gemini API key: https://makersuite.google.com/app/apikey")
        print("   2. Add to .env: GEMINI_API_KEY=your_key_here")
        print("   3. Restart the server")
    else:
        print("🎉 All features are ready to use!")
    
    print()

async def main():
    """Run all demos"""
    print("🔥 Coding Roast & Progress Tracker Demo")
    print("=" * 70)
    print()
    
    await demo_api_status()
    await demo_leetcode_scraping()
    await demo_codeforces_scraping()
    await demo_contest_tracking()
    await demo_ai_roasting()
    await demo_visualization()
    
    print("✅ Demo completed!")
    print()
    print("🚀 To use the MCP server:")
    print("1. Run: python coding_roast_server.py")
    print("2. Server starts on port 8089")
    print("3. Connect via Puch AI with your auth token")
    print("4. Available tools:")
    print("   - roast_leetcode_profile")
    print("   - roast_codeforces_profile")
    print("   - track_progress")
    print("   - upcoming_contests")
    print("   - compare_profiles")
    print()
    print("🎯 Example usage:")
    print("   Tool: roast_leetcode_profile")
    print("   Username: your_leetcode_username")
    print()
    print("   Tool: track_progress")
    print("   Platform: codeforces")
    print("   Username: your_handle")
    print("   Chart_type: both")

if __name__ == "__main__":
    asyncio.run(main())