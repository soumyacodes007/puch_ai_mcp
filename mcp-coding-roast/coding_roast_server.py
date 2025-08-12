import asyncio
from typing import Annotated, List, Dict, Any
import os
from dotenv import load_dotenv
from fastmcp import FastMCP
from fastmcp.server.auth.providers.bearer import BearerAuthProvider, RSAKeyPair
from mcp import ErrorData, McpError
from mcp.server.auth.provider import AccessToken
from mcp.types import TextContent, ImageContent, INVALID_PARAMS, INTERNAL_ERROR
from pydantic import BaseModel, Field

from coding_roast_engine import (
    LeetCodeScraper,
    CodeforcesScraper,
    ContestTracker,
    GeminiRoaster,
    ProgressVisualizer
)

# Load environment variables
load_dotenv()

TOKEN = os.environ.get("AUTH_TOKEN")
MY_NUMBER = os.environ.get("MY_NUMBER")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

assert TOKEN is not None, "Please set AUTH_TOKEN in your .env file"
assert MY_NUMBER is not None, "Please set MY_NUMBER in your .env file"

# Auth Provider
class SimpleBearerAuthProvider(BearerAuthProvider):
    def __init__(self, token: str):
        k = RSAKeyPair.generate()
        super().__init__(public_key=k.public_key, jwks_uri=None, issuer=None, audience=None)
        self.token = token

    async def load_access_token(self, token: str) -> AccessToken | None:
        if token == self.token:
            return AccessToken(
                token=token,
                client_id="puch-client",
                scopes=["*"],
                expires_at=None,
            )
        return None

# Models
class RichToolDescription(BaseModel):
    description: str
    use_when: str
    side_effects: str | None = None

# Initialize components
leetcode_scraper = LeetCodeScraper()
codeforces_scraper = CodeforcesScraper()
contest_tracker = ContestTracker()
gemini_roaster = GeminiRoaster(GEMINI_API_KEY)
visualizer = ProgressVisualizer()

# MCP Server Setup
mcp = FastMCP(
    "Coding Roast & Progress Tracker MCP Server",
    auth=SimpleBearerAuthProvider(TOKEN),
)

# Tool: validate (required by Puch)
@mcp.tool
async def validate() -> str:
    return MY_NUMBER

# Tool: roast_leetcode_profile
ROAST_LEETCODE_DESCRIPTION = RichToolDescription(
    description="Roast a LeetCode profile using AI analysis. Get humorous but constructive feedback on coding performance.",
    use_when="Use this when you want to get a fun roast of someone's LeetCode performance with improvement suggestions.",
    side_effects="Fetches LeetCode profile data and generates AI-powered roast with constructive feedback.",
)

@mcp.tool(description=ROAST_LEETCODE_DESCRIPTION.model_dump_json())
async def roast_leetcode_profile(
    username: Annotated[str, Field(description="LeetCode username to roast")],
    include_suggestions: Annotated[bool, Field(description="Include improvement suggestions")] = True
) -> str:
    """Roast a LeetCode profile with AI-powered humor and analysis"""
    try:
        # Fetch profile data
        profile_data = await leetcode_scraper.get_user_profile(username)
        
        if not profile_data:
            return f"❌ **Profile Not Found**\n\nCouldn't find LeetCode profile for '{username}'. Either:\n- Username doesn't exist\n- Profile is private\n- LeetCode is having issues\n\nDouble-check the username and try again!"
        
        # Extract key stats
        submit_stats = profile_data.get("submitStats", {})
        ac_stats = submit_stats.get("acSubmissionNum", [])
        profile_info = profile_data.get("profile", {})
        
        easy_solved = next((s["count"] for s in ac_stats if s["difficulty"] == "Easy"), 0)
        medium_solved = next((s["count"] for s in ac_stats if s["difficulty"] == "Medium"), 0)
        hard_solved = next((s["count"] for s in ac_stats if s["difficulty"] == "Hard"), 0)
        total_solved = easy_solved + medium_solved + hard_solved
        
        ranking = profile_info.get("ranking", "Unranked")
        real_name = profile_info.get("realName", "Anonymous Coder")
        
        # Generate AI roast
        roast_text = await gemini_roaster.roast_leetcode_profile(profile_data)
        
        # Format response
        result = f"""
🔥 **LeetCode Roast for {username}** 🔥
{'=' * 50}

**👤 Profile Overview:**
- Real Name: {real_name}
- Global Ranking: {ranking}
- Total Problems Solved: {total_solved}

**📊 Problem Breakdown:**
- 🟢 Easy: {easy_solved} solved
- 🟡 Medium: {medium_solved} solved  
- 🔴 Hard: {hard_solved} solved

**🤖 AI Roast:**
{roast_text}

**📈 Quick Stats:**
- Easy/Medium/Hard Ratio: {easy_solved}:{medium_solved}:{hard_solved}
- Difficulty Preference: {'Easy' if easy_solved > medium_solved + hard_solved else 'Balanced' if medium_solved > easy_solved else 'Hard Mode'}
- Coding Level: {'Beginner' if total_solved < 50 else 'Intermediate' if total_solved < 200 else 'Advanced' if total_solved < 500 else 'Expert'}
        """
        
        if include_suggestions:
            suggestions = await gemini_roaster.analyze_progress("LeetCode", profile_data)
            result += f"\n\n**💡 Improvement Suggestions:**\n{suggestions}"
        
        result += f"\n\n**🎯 Next Steps:**\n"
        result += f"- Use 'track_progress' to visualize your journey\n"
        result += f"- Use 'upcoming_contests' to find competitions\n"
        result += f"- Keep grinding and prove the roast wrong! 💪"
        
        return result.strip()
        
    except Exception as e:
        raise McpError(ErrorData(code=INTERNAL_ERROR, message=f"LeetCode roast failed: {str(e)}"))

# Tool: roast_codeforces_profile
ROAST_CODEFORCES_DESCRIPTION = RichToolDescription(
    description="Roast a Codeforces profile using AI analysis. Get humorous feedback on competitive programming performance.",
    use_when="Use this when you want to get a fun roast of someone's Codeforces performance with improvement tips.",
    side_effects="Fetches Codeforces profile data and generates AI-powered roast with competitive programming insights.",
)

@mcp.tool(description=ROAST_CODEFORCES_DESCRIPTION.model_dump_json())
async def roast_codeforces_profile(
    handle: Annotated[str, Field(description="Codeforces handle to roast")],
    include_analysis: Annotated[bool, Field(description="Include detailed performance analysis")] = True
) -> str:
    """Roast a Codeforces profile with AI-powered competitive programming humor"""
    try:
        # Fetch profile data
        user_info = await codeforces_scraper.get_user_info(handle)
        rating_history = await codeforces_scraper.get_user_rating(handle)
        
        if not user_info:
            return f"❌ **Handle Not Found**\n\nCouldn't find Codeforces handle '{handle}'. Either:\n- Handle doesn't exist\n- API is down\n- You typed it wrong (classic programmer mistake)\n\nCheck the handle and try again!"
        
        # Extract key stats
        current_rating = user_info.get("rating", 0)
        max_rating = user_info.get("maxRating", 0)
        rank = user_info.get("rank", "unrated")
        max_rank = user_info.get("maxRank", "unrated")
        contests_count = len(rating_history)
        
        # Calculate additional stats
        if rating_history:
            first_contest = min(rating_history, key=lambda x: x.get("ratingUpdateTimeSeconds", 0))
            last_contest = max(rating_history, key=lambda x: x.get("ratingUpdateTimeSeconds", 0))
            rating_change = last_contest.get("newRating", 0) - first_contest.get("newRating", 1500)
        else:
            rating_change = 0
        
        # Generate AI roast
        roast_text = await gemini_roaster.roast_codeforces_profile(user_info, rating_history)
        
        # Format response
        result = f"""
🔥 **Codeforces Roast for {handle}** 🔥
{'=' * 50}

**👤 Profile Overview:**
- Handle: {handle}
- Current Rating: {current_rating} ({rank})
- Max Rating: {max_rating} ({max_rank})
- Contests Participated: {contests_count}

**📊 Performance Stats:**
- Rating Change: {'+' if rating_change >= 0 else ''}{rating_change}
- Average Rating: {sum(c.get('newRating', 0) for c in rating_history) // len(rating_history) if rating_history else 0}
- Consistency: {'Stable' if abs(rating_change) < 100 else 'Volatile'}

**🤖 AI Roast:**
{roast_text}

**🏆 Rank Analysis:**
- Current Tier: {rank.title()}
- Peak Performance: {max_rank.title()}
- Room for Growth: {'Infinite' if current_rating < 3000 else 'You are already a legend!'}
        """
        
        if include_analysis and rating_history:
            analysis = await gemini_roaster.analyze_progress("Codeforces", {
                "user_info": user_info,
                "rating_history": rating_history[-10:]  # Last 10 contests
            })
            result += f"\n\n**📈 Performance Analysis:**\n{analysis}"
        
        result += f"\n\n**🎯 Next Steps:**\n"
        result += f"- Use 'track_progress' with charts to see your journey\n"
        result += f"- Use 'upcoming_contests' to find your next challenge\n"
        result += f"- Practice more and climb those ratings! 🚀"
        
        return result.strip()
        
    except Exception as e:
        raise McpError(ErrorData(code=INTERNAL_ERROR, message=f"Codeforces roast failed: {str(e)}"))

# Tool: track_progress
TRACK_PROGRESS_DESCRIPTION = RichToolDescription(
    description="Track and visualize coding progress with charts and detailed analysis for LeetCode or Codeforces profiles.",
    use_when="Use this to create visual progress charts and get detailed performance tracking for competitive programming.",
    side_effects="Generates progress charts and comprehensive performance analysis with visual graphs.",
)

@mcp.tool(description=TRACK_PROGRESS_DESCRIPTION.model_dump_json())
async def track_progress(
    platform: Annotated[str, Field(description="Platform: 'leetcode' or 'codeforces'")],
    username: Annotated[str, Field(description="Username/handle for the platform")],
    chart_type: Annotated[str, Field(description="Chart type: 'rating', 'problems', or 'both'")] = "both"
) -> List[TextContent | ImageContent]:
    """Track progress with visual charts and analysis"""
    try:
        platform = platform.lower()
        results = []
        
        if platform == "leetcode":
            # Get LeetCode data
            profile_data = await leetcode_scraper.get_user_profile(username)
            contest_data = await leetcode_scraper.get_contest_history(username)
            
            if not profile_data:
                results.append(TextContent(
                    type="text",
                    text=f"❌ Could not fetch LeetCode profile for '{username}'"
                ))
                return results
            
            # Extract stats
            submit_stats = profile_data.get("submitStats", {})
            ac_stats = submit_stats.get("acSubmissionNum", [])
            
            easy_solved = next((s["count"] for s in ac_stats if s["difficulty"] == "Easy"), 0)
            medium_solved = next((s["count"] for s in ac_stats if s["difficulty"] == "Medium"), 0)
            hard_solved = next((s["count"] for s in ac_stats if s["difficulty"] == "Hard"), 0)
            
            # Create text analysis
            analysis = f"""
📊 **LeetCode Progress Tracking for {username}**

**Current Status:**
- Total Problems: {easy_solved + medium_solved + hard_solved}
- Easy: {easy_solved} | Medium: {medium_solved} | Hard: {hard_solved}
- Global Ranking: {profile_data.get('profile', {}).get('ranking', 'Unranked')}

**Progress Insights:**
- Problem Distribution: {easy_solved/(easy_solved+medium_solved+hard_solved)*100:.1f}% Easy, {medium_solved/(easy_solved+medium_solved+hard_solved)*100:.1f}% Medium, {hard_solved/(easy_solved+medium_solved+hard_solved)*100:.1f}% Hard
- Difficulty Preference: {'Comfort Zone (Easy)' if easy_solved > medium_solved + hard_solved else 'Balanced Approach' if abs(easy_solved - medium_solved) < 20 else 'Challenge Seeker (Hard)'}
- Coding Maturity: {'Beginner' if easy_solved + medium_solved + hard_solved < 100 else 'Intermediate' if easy_solved + medium_solved + hard_solved < 300 else 'Advanced'}

**Recommendations:**
- Focus on {'Medium problems to build algorithmic thinking' if medium_solved < easy_solved else 'Hard problems to master advanced concepts' if hard_solved < medium_solved//2 else 'Contest participation to improve speed'}
            """
            
            results.append(TextContent(type="text", text=analysis.strip()))
            
            # Create problem distribution chart
            if chart_type in ["problems", "both"]:
                problem_stats = {"Easy": easy_solved, "Medium": medium_solved, "Hard": hard_solved}
                chart_base64 = visualizer.create_problem_distribution_chart(problem_stats)
                if chart_base64:
                    results.append(ImageContent(
                        type="image",
                        mimeType="image/png",
                        data=chart_base64
                    ))
        
        elif platform == "codeforces":
            # Get Codeforces data
            user_info = await codeforces_scraper.get_user_info(username)
            rating_history = await codeforces_scraper.get_user_rating(username)
            
            if not user_info:
                results.append(TextContent(
                    type="text",
                    text=f"❌ Could not fetch Codeforces profile for '{username}'"
                ))
                return results
            
            current_rating = user_info.get("rating", 0)
            max_rating = user_info.get("maxRating", 0)
            rank = user_info.get("rank", "unrated")
            contests_count = len(rating_history)
            
            # Calculate trends
            if len(rating_history) >= 5:
                recent_avg = sum(c.get("newRating", 0) for c in rating_history[-5:]) / 5
                older_avg = sum(c.get("newRating", 0) for c in rating_history[-10:-5]) / 5 if len(rating_history) >= 10 else recent_avg
                trend = "📈 Improving" if recent_avg > older_avg else "📉 Declining" if recent_avg < older_avg else "➡️ Stable"
            else:
                trend = "📊 Insufficient data"
            
            # Create text analysis
            analysis = f"""
📊 **Codeforces Progress Tracking for {username}**

**Current Status:**
- Rating: {current_rating} ({rank})
- Peak Rating: {max_rating} ({user_info.get('maxRank', 'unrated')})
- Contests: {contests_count} participated
- Trend: {trend}

**Performance Analysis:**
- Rating Stability: {abs(current_rating - max_rating)} points from peak
- Contest Activity: {'Very Active' if contests_count > 50 else 'Active' if contests_count > 20 else 'Casual' if contests_count > 5 else 'Beginner'}
- Growth Potential: {'High' if current_rating < 1600 else 'Moderate' if current_rating < 2100 else 'Expert Level'}

**Next Milestones:**
- Target Rating: {((current_rating // 100) + 1) * 100} ({['Newbie', 'Pupil', 'Specialist', 'Expert', 'Candidate Master', 'Master', 'International Master', 'Grandmaster'][min((current_rating // 200), 7)]})
- Contests Needed: ~{max(1, (((current_rating // 100) + 1) * 100 - current_rating) // 50)} good performances
            """
            
            results.append(TextContent(type="text", text=analysis.strip()))
            
            # Create rating chart
            if chart_type in ["rating", "both"] and rating_history:
                chart_base64 = visualizer.create_rating_chart(rating_history, "Codeforces")
                if chart_base64:
                    results.append(ImageContent(
                        type="image",
                        mimeType="image/png",
                        data=chart_base64
                    ))
        
        else:
            results.append(TextContent(
                type="text",
                text="❌ Invalid platform. Use 'leetcode' or 'codeforces'"
            ))
        
        return results
        
    except Exception as e:
        raise McpError(ErrorData(code=INTERNAL_ERROR, message=f"Progress tracking failed: {str(e)}"))

# Tool: upcoming_contests
UPCOMING_CONTESTS_DESCRIPTION = RichToolDescription(
    description="Get upcoming competitive programming contests from multiple platforms with details and registration links.",
    use_when="Use this to find upcoming contests on Codeforces, LeetCode, and other competitive programming platforms.",
    side_effects="Fetches real-time contest data from multiple competitive programming platforms.",
)

@mcp.tool(description=UPCOMING_CONTESTS_DESCRIPTION.model_dump_json())
async def upcoming_contests(
    platform_filter: Annotated[str, Field(description="Filter by platform: 'all', 'codeforces', 'leetcode'")] = "all",
    days_ahead: Annotated[int, Field(description="Number of days to look ahead", ge=1, le=30)] = 7
) -> str:
    """Get upcoming competitive programming contests"""
    try:
        contests = await contest_tracker.get_upcoming_contests()
        
        if not contests:
            return """
🏆 **No Upcoming Contests Found**

This could mean:
- All platforms are between contest cycles
- API issues with contest platforms
- Weekend break (contests usually run on weekends)

**What to do while waiting:**
- Practice problems on your preferred platform
- Review past contest problems
- Work on weak algorithmic areas
- Check platform websites directly for updates

**Typical Contest Schedule:**
- **Codeforces**: 2-3 contests per week
- **LeetCode**: Weekly contests every Sunday
- **AtCoder**: Weekly contests on weekends
            """
        
        # Filter contests
        if platform_filter.lower() != "all":
            contests = [c for c in contests if platform_filter.lower() in c.get("platform", "").lower()]
        
        # Filter by days ahead and ensure future contests only
        from datetime import datetime, timedelta
        now = datetime.now()
        cutoff_time = now + timedelta(days=days_ahead)
        
        # Only include contests that start in the future and within the time window
        contests = [
            c for c in contests 
            if c.get("startTime", 0) > now.timestamp() and c.get("startTime", 0) <= cutoff_time.timestamp()
        ]
        
        if not contests:
            return f"🏆 **No Contests in Next {days_ahead} Days**\n\nTry increasing the days_ahead parameter or check different platforms."
        
        result = f"🏆 **Upcoming Contests ({len(contests)} found)**\n\n"
        
        for i, contest in enumerate(contests[:10], 1):  # Limit to 10 contests
            start_time = datetime.fromtimestamp(contest.get("startTime", 0))
            duration_hours = contest.get("durationSeconds", 0) // 3600
            
            result += f"**{i}. {contest.get('name', 'Unknown Contest')}**\n"
            result += f"   🏢 Platform: {contest.get('platform', 'Unknown')}\n"
            result += f"   📅 Start: {start_time.strftime('%Y-%m-%d %H:%M UTC')}\n"
            result += f"   ⏱️ Duration: {duration_hours} hours\n"
            result += f"   🔗 Link: {contest.get('url', 'Check platform website')}\n"
            
            # Add time until contest
            time_until = start_time - datetime.now()
            if time_until.total_seconds() > 0:
                days_until = time_until.days
                hours_until = time_until.seconds // 3600
                result += f"   ⏰ Starts in: {days_until}d {hours_until}h\n"
            
            result += "\n"
        
        result += "💡 **Contest Tips:**\n"
        result += "- Register early to avoid last-minute issues\n"
        result += "- Practice similar problems beforehand\n"
        result += "- Check your timezone for accurate start times\n"
        result += "- Have a backup plan for technical issues\n"
        result += "- Stay hydrated and take breaks during long contests\n\n"
        
        result += "🎯 **Preparation Checklist:**\n"
        result += "- [ ] IDE/editor setup and tested\n"
        result += "- [ ] Template code ready\n"
        result += "- [ ] Common algorithms reviewed\n"
        result += "- [ ] Previous contest problems practiced\n"
        result += "- [ ] Good night's sleep before contest\n"
        
        return result
        
    except Exception as e:
        raise McpError(ErrorData(code=INTERNAL_ERROR, message=f"Contest fetching failed: {str(e)}"))

# Tool: compare_profiles
COMPARE_PROFILES_DESCRIPTION = RichToolDescription(
    description="Compare two competitive programming profiles and roast their relative performance with AI analysis.",
    use_when="Use this to compare two programmers' profiles and get a humorous analysis of who's better and why.",
    side_effects="Fetches both profiles and generates comparative roast with performance insights.",
)

@mcp.tool(description=COMPARE_PROFILES_DESCRIPTION.model_dump_json())
async def compare_profiles(
    platform: Annotated[str, Field(description="Platform: 'leetcode' or 'codeforces'")],
    username1: Annotated[str, Field(description="First username/handle")],
    username2: Annotated[str, Field(description="Second username/handle")],
    roast_style: Annotated[str, Field(description="Roast style: 'friendly', 'savage', or 'constructive'")] = "friendly"
) -> str:
    """Compare two profiles and generate comparative roast"""
    try:
        platform = platform.lower()
        
        if platform == "leetcode":
            profile1 = await leetcode_scraper.get_user_profile(username1)
            profile2 = await leetcode_scraper.get_user_profile(username2)
            
            if not profile1 or not profile2:
                missing = []
                if not profile1: missing.append(username1)
                if not profile2: missing.append(username2)
                return f"❌ Could not find profile(s): {', '.join(missing)}"
            
            # Extract stats for comparison
            def extract_leetcode_stats(profile, username):
                submit_stats = profile.get("submitStats", {})
                ac_stats = submit_stats.get("acSubmissionNum", [])
                
                easy = next((s["count"] for s in ac_stats if s["difficulty"] == "Easy"), 0)
                medium = next((s["count"] for s in ac_stats if s["difficulty"] == "Medium"), 0)
                hard = next((s["count"] for s in ac_stats if s["difficulty"] == "Hard"), 0)
                
                return {
                    "username": username,
                    "easy": easy,
                    "medium": medium,
                    "hard": hard,
                    "total": easy + medium + hard,
                    "ranking": profile.get("profile", {}).get("ranking", "Unranked")
                }
            
            stats1 = extract_leetcode_stats(profile1, username1)
            stats2 = extract_leetcode_stats(profile2, username2)
            
        elif platform == "codeforces":
            user1 = await codeforces_scraper.get_user_info(username1)
            user2 = await codeforces_scraper.get_user_info(username2)
            rating1 = await codeforces_scraper.get_user_rating(username1)
            rating2 = await codeforces_scraper.get_user_rating(username2)
            
            if not user1 or not user2:
                missing = []
                if not user1: missing.append(username1)
                if not user2: missing.append(username2)
                return f"❌ Could not find handle(s): {', '.join(missing)}"
            
            stats1 = {
                "username": username1,
                "rating": user1.get("rating", 0),
                "max_rating": user1.get("maxRating", 0),
                "rank": user1.get("rank", "unrated"),
                "contests": len(rating1)
            }
            
            stats2 = {
                "username": username2,
                "rating": user2.get("rating", 0),
                "max_rating": user2.get("maxRating", 0),
                "rank": user2.get("rank", "unrated"),
                "contests": len(rating2)
            }
        
        else:
            return "❌ Invalid platform. Use 'leetcode' or 'codeforces'"
        
        # Generate comparative analysis using Gemini
        comparison_prompt = f"""
        You are a witty competitive programming commentator comparing two {platform} profiles.
        
        Profile 1 ({username1}): {stats1}
        Profile 2 ({username2}): {stats2}
        
        Generate a {roast_style} comparative roast that:
        1. Compares their performance humorously
        2. Declares a winner and explains why
        3. Roasts both players appropriately
        4. Gives advice to both
        5. Ends with motivation for improvement
        
        Style guide:
        - friendly: Playful banter, encouraging
        - savage: Brutal but funny roasts
        - constructive: Focus on improvement areas
        """
        
        if GEMINI_API_KEY and GEMINI_API_KEY != "your_gemini_api_key_here":
            import httpx
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent?key={GEMINI_API_KEY}",
                    json={
                        "contents": [{
                            "parts": [{"text": comparison_prompt}]
                        }]
                    },
                    timeout=30
                )
                
                if response.status_code == 200:
                    result = response.json()
                    ai_comparison = result.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "AI comparison failed")
                else:
                    ai_comparison = "AI comparison unavailable"
        else:
            ai_comparison = "🤖 Gemini AI not configured for detailed comparison"
        
        # Format final response
        result = f"""
⚔️ **{platform.title()} Profile Battle: {username1} vs {username2}** ⚔️
{'=' * 60}

**📊 Head-to-Head Stats:**
"""
        
        if platform == "leetcode":
            result += f"""
**{username1}:**
- Total Problems: {stats1['total']}
- Easy/Medium/Hard: {stats1['easy']}/{stats1['medium']}/{stats1['hard']}
- Global Ranking: {stats1['ranking']}

**{username2}:**
- Total Problems: {stats2['total']}
- Easy/Medium/Hard: {stats2['easy']}/{stats2['medium']}/{stats2['hard']}
- Global Ranking: {stats2['ranking']}

**🏆 Quick Winner:** {username1 if stats1['total'] > stats2['total'] else username2 if stats2['total'] > stats1['total'] else 'Tie'} (by total problems)
"""
        else:  # codeforces
            result += f"""
**{username1}:**
- Current Rating: {stats1['rating']} ({stats1['rank']})
- Max Rating: {stats1['max_rating']}
- Contests: {stats1['contests']}

**{username2}:**
- Current Rating: {stats2['rating']} ({stats2['rank']})
- Max Rating: {stats2['max_rating']}
- Contests: {stats2['contests']}

**🏆 Quick Winner:** {username1 if stats1['rating'] > stats2['rating'] else username2 if stats2['rating'] > stats1['rating'] else 'Tie'} (by current rating)
"""
        
        result += f"\n**🤖 AI Battle Analysis:**\n{ai_comparison}\n"
        
        result += f"""
**🎯 Battle Conclusion:**
Both of you should stop comparing and start practicing! 😄
The real competition is with yesterday's version of yourself.

**💪 Motivation for Both:**
- Keep grinding and improving
- Learn from each other's strengths
- Participate in more contests
- Focus on consistent practice over comparisons
"""
        
        return result.strip()
        
    except Exception as e:
        raise McpError(ErrorData(code=INTERNAL_ERROR, message=f"Profile comparison failed: {str(e)}"))

# Run MCP Server
async def main():
    print("🔥 Starting Coding Roast & Progress Tracker MCP server on http://0.0.0.0:8089")
    print("🎯 Features: LeetCode/Codeforces roasting, progress tracking, contest updates")
    await mcp.run_async("streamable-http", host="0.0.0.0", port=8089)

if __name__ == "__main__":
    asyncio.run(main())