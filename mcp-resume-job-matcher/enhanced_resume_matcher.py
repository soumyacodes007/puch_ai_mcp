#!/usr/bin/env python3
"""
Enhanced Resume Job Matcher MCP Server with AI-powered search
"""

import asyncio
import json
import re
from typing import Annotated, List, Dict, Any, Optional
import os
from dotenv import load_dotenv
from fastmcp import FastMCP
from fastmcp.server.auth.providers.bearer import BearerAuthProvider, RSAKeyPair
from mcp import ErrorData, McpError
from mcp.server.auth.provider import AccessToken
from mcp.types import TextContent, INVALID_PARAMS, INTERNAL_ERROR
from pydantic import BaseModel, Field

# Import the enhanced search engine
from enhanced_job_search import EnhancedJobSearchEngine, ResumeParser, ResumeProfile

# Load environment variables
load_dotenv()

TOKEN = os.environ.get("AUTH_TOKEN")
MY_NUMBER = os.environ.get("MY_NUMBER")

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

# Initialize the enhanced search engine
search_engine = EnhancedJobSearchEngine()

# MCP Server Setup
mcp = FastMCP(
    "Enhanced Resume Job Matcher MCP Server",
    auth=SimpleBearerAuthProvider(TOKEN),
)

# Tool: validate (required by Puch)
@mcp.tool
async def validate() -> str:
    return MY_NUMBER

# Tool: parse_resume
PARSE_RESUME_DESCRIPTION = RichToolDescription(
    description="Parse a resume text and extract structured information like skills, experience, and job titles.",
    use_when="Use this when you have resume text and want to extract structured data from it.",
    side_effects="Returns structured resume profile with skills, experience, and other relevant information.",
)

@mcp.tool(description=PARSE_RESUME_DESCRIPTION.model_dump_json())
async def parse_resume(
    resume_text: Annotated[str, Field(description="The full text content of the resume to parse")]
) -> str:
    """Parse resume text and return structured profile information"""
    try:
        profile = ResumeParser.parse_resume(resume_text)
        
        result = f"""
📄 **Resume Analysis Complete**

**Skills Identified:** {', '.join(profile.skills) if profile.skills else 'None detected'}

**Experience:** {profile.experience_years} years

**Job Titles:** {', '.join(profile.job_titles) if profile.job_titles else 'None detected'}

**Profile Summary:**
- Total skills detected: {len(profile.skills)}
- Experience level: {'Entry' if profile.experience_years < 2 else 'Mid' if profile.experience_years < 5 else 'Senior'}
- Career focus: {profile.job_titles[0] if profile.job_titles else 'General'}

This profile will be used for job matching. Use the 'enhanced_job_search' tool next.
        """
        
        return result.strip()
        
    except Exception as e:
        raise McpError(ErrorData(code=INTERNAL_ERROR, message=f"Failed to parse resume: {str(e)}"))

# Tool: enhanced_job_search
ENHANCED_JOB_SEARCH_DESCRIPTION = RichToolDescription(
    description="Search for jobs using AI-powered matching with multiple search engines including Gemini AI, Serper, and Tavily.",
    use_when="Use this to find jobs that match a resume profile using advanced AI search capabilities.",
    side_effects="Searches multiple job platforms and returns ranked job matches with direct job links.",
)

@mcp.tool(description=ENHANCED_JOB_SEARCH_DESCRIPTION.model_dump_json())
async def enhanced_job_search(
    resume_text: Annotated[str, Field(description="The resume text to match against jobs")],
    job_query: Annotated[str, Field(description="Search query for jobs (e.g., 'software engineer', 'data scientist')")],
    num_results: Annotated[int, Field(description="Number of job results to return", ge=1, le=20)] = 10
) -> str:
    """Find and rank jobs using enhanced AI-powered search"""
    try:
        # Parse the resume
        profile = ResumeParser.parse_resume(resume_text)
        
        # Use comprehensive search
        jobs = await search_engine.comprehensive_job_search(profile, job_query, num_results)
        
        if not jobs:
            return f"❌ No jobs found for query: '{job_query}'. Try a different search term or check API configurations."
        
        # Format results
        result = f"🎯 **Enhanced Job Search Results for '{job_query}'**\n\n"
        result += f"**Resume Profile:** {len(profile.skills)} skills, {profile.experience_years} years experience\n"
        result += f"**Search Sources:** Multiple AI-powered engines\n\n"
        
        for i, job in enumerate(jobs[:num_results], 1):
            result += f"**{i}. {job.title}**\n"
            result += f"   🏢 Company: {job.company}\n"
            result += f"   📍 Location: {job.location}\n"
            result += f"   🔍 Source: {job.source}\n"
            result += f"   🔗 Apply: {job.url}\n"
            if job.description:
                result += f"   📝 Description: {job.description[:100]}...\n"
            result += "\n"
        
        return result
        
    except Exception as e:
        raise McpError(ErrorData(code=INTERNAL_ERROR, message=f"Failed to search jobs: {str(e)}"))

# Tool: ai_job_recommendations
AI_JOB_RECOMMENDATIONS_DESCRIPTION = RichToolDescription(
    description="Get AI-powered job recommendations specifically tailored to a resume using Gemini AI analysis.",
    use_when="Use this when you want intelligent job recommendations that go beyond keyword matching.",
    side_effects="Uses Gemini AI to analyze resume and provide personalized job recommendations with match scores.",
)

@mcp.tool(description=AI_JOB_RECOMMENDATIONS_DESCRIPTION.model_dump_json())
async def ai_job_recommendations(
    resume_text: Annotated[str, Field(description="The resume text to analyze")],
    career_goal: Annotated[str, Field(description="Desired career direction or job title")] = "software engineer",
    num_results: Annotated[int, Field(description="Number of recommendations to return", ge=1, le=15)] = 8
) -> str:
    """Get AI-powered job recommendations using Gemini"""
    try:
        profile = ResumeParser.parse_resume(resume_text)
        
        # Use Gemini specifically for intelligent recommendations
        if search_engine.gemini and search_engine.gemini.model:
            jobs = await search_engine.gemini.search_jobs_with_ai(profile, career_goal, num_results)
            
            if jobs:
                result = f"🤖 **AI-Powered Job Recommendations for '{career_goal}'**\n\n"
                result += f"**Analysis by:** Gemini AI\n"
                result += f"**Resume Profile:** {len(profile.skills)} skills, {profile.experience_years} years experience\n\n"
                
                for i, job in enumerate(jobs, 1):
                    result += f"**{i}. {job.title}** - {job.company}\n"
                    result += f"   📍 {job.location}\n"
                    result += f"   🔗 {job.url}\n"
                    if job.description:
                        result += f"   💡 {job.description}\n"
                    result += "\n"
                
                return result
            else:
                return f"❌ Gemini AI could not generate recommendations. Try the 'enhanced_job_search' tool instead."
        else:
            return f"❌ Gemini AI is not configured. Please set GEMINI_API_KEY in your .env file."
        
    except Exception as e:
        raise McpError(ErrorData(code=INTERNAL_ERROR, message=f"Failed to get AI recommendations: {str(e)}"))

# Tool: search_status
SEARCH_STATUS_DESCRIPTION = RichToolDescription(
    description="Check the status of all configured search engines and APIs.",
    use_when="Use this to troubleshoot search issues or verify API configurations.",
    side_effects="Returns status of Gemini AI, Serper, Tavily, and fallback search capabilities.",
)

@mcp.tool(description=SEARCH_STATUS_DESCRIPTION.model_dump_json())
async def search_status() -> str:
    """Check the status of all search engines"""
    try:
        result = "🔍 **Search Engine Status**\n\n"
        
        # Check Gemini AI
        if search_engine.gemini and search_engine.gemini.model:
            result += "✅ **Gemini AI:** Configured and ready\n"
        elif search_engine.gemini and search_engine.gemini.api_key:
            result += "⚠️ **Gemini AI:** API key set but model initialization failed\n"
        else:
            result += "❌ **Gemini AI:** Not configured (set GEMINI_API_KEY)\n"
        
        # Check Serper
        if search_engine.serper and search_engine.serper.api_key and search_engine.serper.api_key != "your_serper_api_key_here":
            result += "✅ **Serper (Google Search):** Configured and ready\n"
        else:
            result += "❌ **Serper:** Not configured (set SERPER_API_KEY)\n"
        
        # Check Tavily
        if search_engine.tavily and search_engine.tavily.api_key and search_engine.tavily.api_key != "your_tavily_api_key_here":
            result += "✅ **Tavily (Web Search):** Configured and ready\n"
        else:
            result += "❌ **Tavily:** Not configured (set TAVILY_API_KEY)\n"
        
        # Fallback is always available
        result += "✅ **Fallback Search:** Always available\n\n"
        
        # Count configured engines
        configured_count = sum([
            bool(search_engine.gemini and search_engine.gemini.model),
            bool(search_engine.serper and search_engine.serper.api_key and search_engine.serper.api_key != "your_serper_api_key_here"),
            bool(search_engine.tavily and search_engine.tavily.api_key and search_engine.tavily.api_key != "your_tavily_api_key_here")
        ])
        
        result += f"**Summary:** {configured_count}/3 premium search engines configured\n"
        
        if configured_count == 0:
            result += "\n⚠️ **Recommendation:** Configure at least one API for better results:\n"
            result += "- Gemini AI: https://makersuite.google.com/app/apikey\n"
            result += "- Serper: https://serper.dev/api-key\n"
            result += "- Tavily: https://tavily.com/\n"
        
        return result
        
    except Exception as e:
        raise McpError(ErrorData(code=INTERNAL_ERROR, message=f"Failed to check search status: {str(e)}"))

# Tool: analyze_job_fit (enhanced version)
ANALYZE_JOB_FIT_DESCRIPTION = RichToolDescription(
    description="Analyze how well a resume fits a specific job description with detailed AI-powered feedback.",
    use_when="Use this when you have both a resume and a specific job description to analyze compatibility.",
    side_effects="Returns detailed analysis of job fit including match score, skills gap, and AI-powered recommendations.",
)

@mcp.tool(description=ANALYZE_JOB_FIT_DESCRIPTION.model_dump_json())
async def analyze_job_fit(
    resume_text: Annotated[str, Field(description="The resume text to analyze")],
    job_description: Annotated[str, Field(description="The job description to match against")],
    job_title: Annotated[str, Field(description="The job title")] = "Job Position",
    company_name: Annotated[str, Field(description="The company name")] = "Company"
) -> str:
    """Analyze detailed fit between resume and specific job description"""
    try:
        profile = ResumeParser.parse_resume(resume_text)
        
        # Calculate basic match score
        job_text = job_description.lower()
        skill_matches = sum(1 for skill in profile.skills if skill in job_text)
        skill_score = skill_matches / max(len(profile.skills), 1) * 0.4
        
        title_matches = sum(1 for title in profile.job_titles if title in job_text)
        title_score = title_matches / max(len(profile.job_titles), 1) * 0.3
        
        keyword_matches = sum(1 for keyword in profile.keywords[:20] if keyword in job_text)
        keyword_score = keyword_matches / 20 * 0.3
        
        match_score = min(skill_score + title_score + keyword_score, 1.0)
        match_percentage = int(match_score * 100)
        
        # Find matching and missing skills
        matching_skills = [skill for skill in profile.skills if skill in job_text]
        job_skills = ResumeParser.extract_skills(job_description)
        missing_skills = [skill for skill in job_skills if skill not in profile.skills]
        
        # Determine fit level
        if match_percentage >= 80:
            fit_level = "🟢 Excellent Fit"
            recommendation = "Strong candidate - apply immediately!"
        elif match_percentage >= 60:
            fit_level = "🟡 Good Fit"
            recommendation = "Good candidate - consider applying with tailored resume."
        elif match_percentage >= 40:
            fit_level = "🟠 Moderate Fit"
            recommendation = "Possible fit - focus on highlighting relevant experience."
        else:
            fit_level = "🔴 Low Fit"
            recommendation = "Consider gaining more relevant skills before applying."
        
        result = f"""
🎯 **Enhanced Job Fit Analysis**

**Position:** {job_title} at {company_name}
**Overall Match:** {match_percentage}% - {fit_level}

**📊 Detailed Analysis:**
- Resume Skills: {len(profile.skills)} identified
- Experience Level: {profile.experience_years} years
- Matching Skills: {len(matching_skills)} skills align
- Skills Gap: {len(missing_skills)} skills to develop

**✅ Your Strengths:**
{chr(10).join(f"• {skill.title()}" for skill in matching_skills[:5]) if matching_skills else "• No direct skill matches found"}

**📚 Skills to Develop:**
{chr(10).join(f"• {skill.title()}" for skill in missing_skills[:5]) if missing_skills else "• No additional skills needed"}

**💡 Recommendation:** {recommendation}

**🚀 Next Steps:**
1. Tailor your resume to highlight matching skills
2. Research the company and role requirements
3. Prepare examples demonstrating relevant experience
4. Consider learning the missing skills if time permits

**📈 Match Breakdown:**
- Skill Alignment: {int(skill_score * 100)}%
- Title Relevance: {int(title_score * 100)}%
- Keyword Match: {int(keyword_score * 100)}%
        """
        
        return result.strip()
        
    except Exception as e:
        raise McpError(ErrorData(code=INTERNAL_ERROR, message=f"Failed to analyze job fit: {str(e)}"))

# Run MCP Server
async def main():
    print("🚀 Starting Enhanced Resume Job Matcher MCP server on http://0.0.0.0:8089")
    print("🔍 Available search engines:")
    
    if search_engine.gemini and search_engine.gemini.model:
        print("   ✅ Gemini AI - Ready")
    else:
        print("   ❌ Gemini AI - Not configured")
    
    if search_engine.serper and search_engine.serper.api_key != "your_serper_api_key_here":
        print("   ✅ Serper - Ready")
    else:
        print("   ❌ Serper - Not configured")
    
    if search_engine.tavily and search_engine.tavily.api_key != "your_tavily_api_key_here":
        print("   ✅ Tavily - Ready")
    else:
        print("   ❌ Tavily - Not configured")
    
    print("   ✅ Fallback Search - Always available")
    print()
    
    await mcp.run_async("streamable-http", host="0.0.0.0", port=8089)

if __name__ == "__main__":
    asyncio.run(main())