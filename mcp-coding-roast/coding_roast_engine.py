import asyncio
import json
import re
from typing import Annotated, List, Dict, Any, Optional, Tuple
import os
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from io import BytesIO
import base64
from dotenv import load_dotenv

import httpx
from bs4 import BeautifulSoup

# Load environment variables
load_dotenv()

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

class LeetCodeScraper:
    """Scrape LeetCode profile data"""
    
    def __init__(self):
        self.base_url = "https://leetcode.com"
        self.graphql_url = "https://leetcode.com/graphql"
    
    async def get_user_profile(self, username: str) -> Dict[str, Any]:
        """Get comprehensive LeetCode profile data"""
        try:
            async with httpx.AsyncClient() as client:
                # Get basic profile info
                profile_query = {
                    "query": """
                    query getUserProfile($username: String!) {
                        matchedUser(username: $username) {
                            username
                            profile {
                                realName
                                aboutMe
                                userAvatar
                                location
                                websites
                                skillTags
                                ranking
                            }
                            submitStats {
                                acSubmissionNum {
                                    difficulty
                                    count
                                    submissions
                                }
                                totalSubmissionNum {
                                    difficulty
                                    count
                                    submissions
                                }
                            }
                            badges {
                                id
                                displayName
                                icon
                                creationDate
                            }
                        }
                    }
                    """,
                    "variables": {"username": username}
                }
                
                response = await client.post(
                    self.graphql_url,
                    json=profile_query,
                    headers={"Content-Type": "application/json"}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return data.get("data", {}).get("matchedUser", {})
                
                return {}
        except Exception as e:
            print(f"LeetCode scraping error: {e}")
            return {}
    
    async def get_contest_history(self, username: str) -> List[Dict[str, Any]]:
        """Get contest participation history"""
        try:
            async with httpx.AsyncClient() as client:
                contest_query = {
                    "query": """
                    query userContestRankingInfo($username: String!) {
                        userContestRanking(username: $username) {
                            attendedContestsCount
                            rating
                            globalRanking
                            totalParticipants
                            topPercentage
                            badge {
                                name
                            }
                        }
                        userContestRankingHistory(username: $username) {
                            attended
                            trendDirection
                            problemsSolved
                            totalProblems
                            finishTimeInSeconds
                            rating
                            ranking
                            contest {
                                title
                                startTime
                            }
                        }
                    }
                    """,
                    "variables": {"username": username}
                }
                
                response = await client.post(
                    self.graphql_url,
                    json=contest_query,
                    headers={"Content-Type": "application/json"}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return data.get("data", {})
                
                return {}
        except Exception as e:
            print(f"Contest history error: {e}")
            return {}

class CodeforcesScraper:
    """Scrape Codeforces profile data"""
    
    def __init__(self):
        self.base_url = "https://codeforces.com/api"
    
    async def get_user_info(self, handle: str) -> Dict[str, Any]:
        """Get Codeforces user information"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/user.info?handles={handle}",
                    timeout=30
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get("status") == "OK":
                        return data.get("result", [{}])[0]
                
                return {}
        except Exception as e:
            print(f"Codeforces user info error: {e}")
            return {}
    
    async def get_user_rating(self, handle: str) -> List[Dict[str, Any]]:
        """Get rating history"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/user.rating?handle={handle}",
                    timeout=30
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get("status") == "OK":
                        return data.get("result", [])
                
                return []
        except Exception as e:
            print(f"Codeforces rating error: {e}")
            return []
    
    async def get_user_submissions(self, handle: str, count: int = 100) -> List[Dict[str, Any]]:
        """Get recent submissions"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/user.status?handle={handle}&from=1&count={count}",
                    timeout=30
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get("status") == "OK":
                        return data.get("result", [])
                
                return []
        except Exception as e:
            print(f"Codeforces submissions error: {e}")
            return []

class ContestTracker:
    """Track upcoming contests from multiple platforms"""
    
    async def get_upcoming_contests(self) -> List[Dict[str, Any]]:
        """Get upcoming contests from various platforms"""
        contests = []
        
        # Get Codeforces contests
        cf_contests = await self._get_codeforces_contests()
        contests.extend(cf_contests)
        
        # Get LeetCode contests
        lc_contests = await self._get_leetcode_contests()
        contests.extend(lc_contests)
        
        # Get AtCoder contests
        ac_contests = await self._get_atcoder_contests()
        contests.extend(ac_contests)
        
        # Filter out past contests and sort by start time
        current_time = datetime.now().timestamp()
        future_contests = [c for c in contests if c.get('startTime', 0) > current_time]
        future_contests.sort(key=lambda x: x.get('startTime', 0))
        
        return future_contests
    
    async def _get_codeforces_contests(self) -> List[Dict[str, Any]]:
        """Get upcoming Codeforces contests"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    "https://codeforces.com/api/contest.list",
                    timeout=30
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get("status") == "OK":
                        contests = data.get("result", [])
                        current_time = datetime.now().timestamp()
                        
                        # Filter upcoming contests (phase BEFORE and startTime in future)
                        upcoming = []
                        for contest in contests:
                            phase = contest.get("phase")
                            start_time = contest.get("startTimeSeconds", 0)
                            
                            # Only include contests that are BEFORE phase AND start in the future
                            if phase == "BEFORE" and start_time > current_time:
                                upcoming.append({
                                    **contest,
                                    "platform": "Codeforces",
                                    "url": f"https://codeforces.com/contest/{contest.get('id')}",
                                    "startTime": start_time  # Ensure consistent naming
                                })
                        
                        # Sort by start time (earliest first)
                        upcoming.sort(key=lambda x: x.get("startTime", 0))
                        return upcoming[:10]  # Limit to 10 upcoming
                
                return []
        except Exception as e:
            print(f"Codeforces contests error: {e}")
            return []
    
    async def _get_leetcode_contests(self) -> List[Dict[str, Any]]:
        """Get upcoming LeetCode contests by scraping"""
        try:
            async with httpx.AsyncClient() as client:
                # Try to scrape LeetCode contest page
                response = await client.get(
                    "https://leetcode.com/contest/",
                    headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
                    timeout=30
                )
                
                if response.status_code == 200:
                    from bs4 import BeautifulSoup
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # Look for contest information in the page
                    contests = []
                    
                    # Try to find contest cards or similar elements
                    contest_elements = soup.find_all(['div', 'a'], class_=lambda x: x and 'contest' in x.lower())
                    
                    # If we can't scrape properly, return predictable upcoming contests
                    if not contest_elements:
                        now = datetime.now()
                        # LeetCode typically has weekly contests on Sundays
                        days_until_sunday = (6 - now.weekday()) % 7
                        if days_until_sunday == 0:  # Today is Sunday
                            days_until_sunday = 7  # Next Sunday
                        
                        next_weekly = now + timedelta(days=days_until_sunday)
                        next_weekly = next_weekly.replace(hour=10, minute=30, second=0, microsecond=0)  # 10:30 AM UTC
                        
                        contests.append({
                            "id": f"weekly-contest-{next_weekly.strftime('%Y%m%d')}",
                            "name": f"Weekly Contest {next_weekly.strftime('%Y-%m-%d')}",
                            "platform": "LeetCode",
                            "phase": "BEFORE",
                            "startTime": int(next_weekly.timestamp()),
                            "durationSeconds": 5400,  # 1.5 hours
                            "url": "https://leetcode.com/contest/"
                        })
                        
                        # Add biweekly contest (every 2 weeks on Saturday)
                        days_until_biweekly = (5 - now.weekday()) % 14  # Saturday every 2 weeks
                        if days_until_biweekly <= 1:
                            days_until_biweekly += 14
                        
                        next_biweekly = now + timedelta(days=days_until_biweekly)
                        next_biweekly = next_biweekly.replace(hour=10, minute=30, second=0, microsecond=0)
                        
                        contests.append({
                            "id": f"biweekly-contest-{next_biweekly.strftime('%Y%m%d')}",
                            "name": f"Biweekly Contest {next_biweekly.strftime('%Y-%m-%d')}",
                            "platform": "LeetCode",
                            "phase": "BEFORE", 
                            "startTime": int(next_biweekly.timestamp()),
                            "durationSeconds": 5400,  # 1.5 hours
                            "url": "https://leetcode.com/contest/"
                        })
                    
                    return contests
                
                return []
        except Exception as e:
            print(f"LeetCode contests error: {e}")
            # Fallback to predictable schedule
            now = datetime.now()
            next_sunday = now + timedelta(days=(6 - now.weekday()) % 7 or 7)
            next_sunday = next_sunday.replace(hour=10, minute=30, second=0, microsecond=0)
            
            return [{
                "id": "weekly-contest-upcoming",
                "name": "Weekly Contest (Next Sunday)",
                "platform": "LeetCode",
                "phase": "BEFORE",
                "startTime": int(next_sunday.timestamp()),
                "durationSeconds": 5400,
                "url": "https://leetcode.com/contest/"
            }]
    
    async def _get_atcoder_contests(self) -> List[Dict[str, Any]]:
        """Get upcoming AtCoder contests"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    "https://atcoder.jp/contests/",
                    headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
                    timeout=30
                )
                
                if response.status_code == 200:
                    from bs4 import BeautifulSoup
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    contests = []
                    current_time = datetime.now().timestamp()
                    
                    # Look for upcoming contests table
                    upcoming_table = soup.find('div', {'id': 'contest-table-upcoming'})
                    if upcoming_table:
                        rows = upcoming_table.find_all('tr')[1:]  # Skip header
                        
                        for row in rows[:5]:  # Limit to 5 contests
                            cells = row.find_all('td')
                            if len(cells) >= 2:
                                # Extract contest name and link
                                contest_link = cells[1].find('a')
                                if contest_link:
                                    contest_name = contest_link.get_text(strip=True)
                                    contest_url = "https://atcoder.jp" + contest_link.get('href', '')
                                    
                                    # Try to extract start time (this is approximate)
                                    time_cell = cells[0].get_text(strip=True) if cells else ""
                                    
                                    # For now, use a placeholder time (AtCoder contests usually on weekends)
                                    next_weekend = datetime.now() + timedelta(days=(5 - datetime.now().weekday()) % 7 + 1)
                                    next_weekend = next_weekend.replace(hour=21, minute=0, second=0, microsecond=0)  # 9 PM JST
                                    
                                    contests.append({
                                        "id": contest_url.split('/')[-1],
                                        "name": contest_name,
                                        "platform": "AtCoder",
                                        "phase": "BEFORE",
                                        "startTime": int(next_weekend.timestamp()),
                                        "durationSeconds": 6000,  # ~100 minutes typical
                                        "url": contest_url
                                    })
                    
                    return contests
                
                return []
        except Exception as e:
            print(f"AtCoder contests error: {e}")
            return []

class GeminiRoaster:
    """Use Gemini AI to generate roasts and analysis"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent"
    
    async def roast_leetcode_profile(self, profile_data: Dict[str, Any]) -> str:
        """Generate a roast based on LeetCode profile"""
        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            return "🤖 Gemini AI not configured. Add GEMINI_API_KEY to roast your coding skills!"
        
        # Extract key stats
        submit_stats = profile_data.get("submitStats", {})
        ac_stats = submit_stats.get("acSubmissionNum", [])
        total_stats = submit_stats.get("totalSubmissionNum", [])
        
        easy_solved = next((s["count"] for s in ac_stats if s["difficulty"] == "Easy"), 0)
        medium_solved = next((s["count"] for s in ac_stats if s["difficulty"] == "Medium"), 0)
        hard_solved = next((s["count"] for s in ac_stats if s["difficulty"] == "Hard"), 0)
        
        easy_total = next((s["submissions"] for s in total_stats if s["difficulty"] == "Easy"), 1)
        medium_total = next((s["submissions"] for s in total_stats if s["difficulty"] == "Medium"), 1)
        hard_total = next((s["submissions"] for s in total_stats if s["difficulty"] == "Hard"), 1)
        
        profile_info = profile_data.get("profile", {})
        ranking = profile_info.get("ranking", "Unranked")
        
        prompt = f"""
        You are a witty, sarcastic coding mentor who roasts programmers' LeetCode performance in a fun but constructive way. 
        
        Here's the LeetCode profile data:
        - Easy problems solved: {easy_solved} (out of {easy_total} attempts)
        - Medium problems solved: {medium_solved} (out of {medium_total} attempts)
        - Hard problems solved: {hard_solved} (out of {hard_total} attempts)
        - Global ranking: {ranking}
        - Total solved: {easy_solved + medium_solved + hard_solved}
        
        Generate a humorous roast (2-3 paragraphs) that:
        1. Makes fun of their stats in a playful way
        2. Gives constructive advice
        3. Motivates them to improve
        4. Uses coding/programming humor and references
        5. Ends on an encouraging note
        
        Be witty but not mean-spirited. Think of it as friendly banter between programmers.
        """
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}?key={self.api_key}",
                    json={
                        "contents": [{
                            "parts": [{"text": prompt}]
                        }]
                    },
                    timeout=30
                )
                
                if response.status_code == 200:
                    result = response.json()
                    return result.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "Failed to generate roast")
                
                return "🤖 Roast generation failed. Maybe your code is too perfect to roast?"
        except Exception as e:
            return f"🤖 Roast failed: {str(e)}"
    
    async def roast_codeforces_profile(self, user_info: Dict[str, Any], rating_history: List[Dict[str, Any]]) -> str:
        """Generate a roast based on Codeforces profile"""
        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            return "🤖 Gemini AI not configured. Add GEMINI_API_KEY to roast your coding skills!"
        
        current_rating = user_info.get("rating", 0)
        max_rating = user_info.get("maxRating", 0)
        rank = user_info.get("rank", "unrated")
        max_rank = user_info.get("maxRank", "unrated")
        contests_participated = len(rating_history)
        
        # Calculate rating trend
        recent_contests = rating_history[-5:] if len(rating_history) >= 5 else rating_history
        rating_trend = "stable"
        if len(recent_contests) >= 2:
            if recent_contests[-1]["newRating"] > recent_contests[0]["newRating"]:
                rating_trend = "improving"
            elif recent_contests[-1]["newRating"] < recent_contests[0]["newRating"]:
                rating_trend = "declining"
        
        prompt = f"""
        You are a sarcastic competitive programming coach who roasts Codeforces performance with humor and wit.
        
        Here's the Codeforces profile data:
        - Current rating: {current_rating}
        - Max rating: {max_rating}
        - Current rank: {rank}
        - Max rank: {max_rank}
        - Contests participated: {contests_participated}
        - Recent trend: {rating_trend}
        
        Generate a humorous roast (2-3 paragraphs) that:
        1. Makes fun of their rating and performance
        2. References competitive programming culture
        3. Gives advice on improvement
        4. Uses algorithm/data structure humor
        5. Motivates them to practice more
        
        Be playfully sarcastic but ultimately encouraging. Think Gordon Ramsay but for competitive programming.
        """
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}?key={self.api_key}",
                    json={
                        "contents": [{
                            "parts": [{"text": prompt}]
                        }]
                    },
                    timeout=30
                )
                
                if response.status_code == 200:
                    result = response.json()
                    return result.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "Failed to generate roast")
                
                return "🤖 Roast generation failed. Your rating is probably too low to compute!"
        except Exception as e:
            return f"🤖 Roast failed: {str(e)}"
    
    async def analyze_progress(self, platform: str, data: Dict[str, Any]) -> str:
        """Analyze progress and give improvement suggestions"""
        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            return "🤖 Gemini AI not configured for progress analysis."
        
        prompt = f"""
        You are an expert competitive programming coach analyzing a {platform} profile.
        
        Profile data: {json.dumps(data, indent=2)}
        
        Provide a detailed analysis including:
        1. Strengths and weaknesses
        2. Specific areas for improvement
        3. Recommended practice strategy
        4. Goal setting suggestions
        5. Timeline for improvement
        
        Be constructive and specific with actionable advice.
        """
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}?key={self.api_key}",
                    json={
                        "contents": [{
                            "parts": [{"text": prompt}]
                        }]
                    },
                    timeout=30
                )
                
                if response.status_code == 200:
                    result = response.json()
                    return result.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "Analysis failed")
                
                return "🤖 Analysis failed. Try again later."
        except Exception as e:
            return f"🤖 Analysis failed: {str(e)}"

class ProgressVisualizer:
    """Create progress visualization charts"""
    
    @staticmethod
    def create_rating_chart(rating_history: List[Dict[str, Any]], platform: str) -> str:
        """Create rating progress chart and return as base64 image"""
        if not rating_history:
            return ""
        
        try:
            # Extract data
            dates = []
            ratings = []
            
            for contest in rating_history:
                if platform.lower() == "codeforces":
                    dates.append(datetime.fromtimestamp(contest.get("ratingUpdateTimeSeconds", 0)))
                    ratings.append(contest.get("newRating", 0))
                else:  # LeetCode or other
                    dates.append(datetime.fromtimestamp(contest.get("timestamp", 0)))
                    ratings.append(contest.get("rating", 0))
            
            # Create plot
            plt.figure(figsize=(12, 6))
            plt.plot(dates, ratings, marker='o', linewidth=2, markersize=4)
            plt.title(f'{platform} Rating Progress', fontsize=16, fontweight='bold')
            plt.xlabel('Date', fontsize=12)
            plt.ylabel('Rating', fontsize=12)
            plt.grid(True, alpha=0.3)
            
            # Format x-axis
            plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
            plt.gca().xaxis.set_major_locator(mdates.MonthLocator(interval=2))
            plt.xticks(rotation=45)
            
            # Add rating ranges for Codeforces
            if platform.lower() == "codeforces":
                plt.axhline(y=1200, color='gray', linestyle='--', alpha=0.5, label='Pupil')
                plt.axhline(y=1400, color='green', linestyle='--', alpha=0.5, label='Specialist')
                plt.axhline(y=1600, color='cyan', linestyle='--', alpha=0.5, label='Expert')
                plt.axhline(y=1900, color='blue', linestyle='--', alpha=0.5, label='Candidate Master')
                plt.axhline(y=2100, color='purple', linestyle='--', alpha=0.5, label='Master')
                plt.legend()
            
            plt.tight_layout()
            
            # Convert to base64
            buffer = BytesIO()
            plt.savefig(buffer, format='png', dpi=150, bbox_inches='tight')
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.getvalue()).decode()
            plt.close()
            
            return image_base64
            
        except Exception as e:
            print(f"Chart creation error: {e}")
            return ""
    
    @staticmethod
    def create_problem_distribution_chart(problem_stats: Dict[str, int]) -> str:
        """Create problem difficulty distribution chart"""
        if not problem_stats:
            return ""
        
        try:
            difficulties = list(problem_stats.keys())
            counts = list(problem_stats.values())
            colors = ['#4CAF50', '#FF9800', '#F44336']  # Green, Orange, Red
            
            plt.figure(figsize=(8, 6))
            bars = plt.bar(difficulties, counts, color=colors[:len(difficulties)])
            plt.title('Problems Solved by Difficulty', fontsize=16, fontweight='bold')
            plt.xlabel('Difficulty', fontsize=12)
            plt.ylabel('Problems Solved', fontsize=12)
            
            # Add value labels on bars
            for bar in bars:
                height = bar.get_height()
                plt.text(bar.get_x() + bar.get_width()/2., height,
                        f'{int(height)}', ha='center', va='bottom')
            
            plt.tight_layout()
            
            # Convert to base64
            buffer = BytesIO()
            plt.savefig(buffer, format='png', dpi=150, bbox_inches='tight')
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.getvalue()).decode()
            plt.close()
            
            return image_base64
            
        except Exception as e:
            print(f"Chart creation error: {e}")
            return ""

# Data models for structured responses
class ProfileStats:
    def __init__(self, platform: str, username: str):
        self.platform = platform
        self.username = username
        self.rating = 0
        self.max_rating = 0
        self.rank = "Unranked"
        self.problems_solved = 0
        self.contests_participated = 0
        self.badges = []
        self.recent_activity = []

class RoastResponse:
    def __init__(self, roast_text: str, stats: ProfileStats, suggestions: List[str]):
        self.roast_text = roast_text
        self.stats = stats
        self.suggestions = suggestions