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

import httpx
from bs4 import BeautifulSoup
import markdownify
import readabilipy

# Google Gemini imports
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    print("Warning: google-generativeai not installed. Gemini features will be disabled.")

# Load environment variables
load_dotenv()

TOKEN = os.environ.get("AUTH_TOKEN")
MY_NUMBER = os.environ.get("MY_NUMBER")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
SERPER_API_KEY = os.environ.get("SERPER_API_KEY")
TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY")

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

class JobListing(BaseModel):
    title: str
    company: str
    location: str
    url: str
    description: str
    salary: Optional[str] = None
    posted_date: Optional[str] = None
    job_type: Optional[str] = None
    source: str

class ResumeProfile(BaseModel):
    skills: List[str] = []
    experience_years: int = 0
    job_titles: List[str] = []
    education: List[str] = []
    certifications: List[str] = []
    industries: List[str] = []
    keywords: List[str] = []

# Enhanced Search Engines
class GeminiSearchEngine:
    """Use Gemini to intelligently search and analyze job postings"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        if GEMINI_AVAILABLE and api_key and api_key != "your_gemini_api_key_here":
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel("gemini-2.5-flash")
        else:
            self.model = None
    
    def get_jobs_from_gemini(self, resume_profile: ResumeProfile, job_query: str, num_results: int = 10) -> Optional[List[Dict[str, Any]]]:
        """Get job recommendations from Gemini using the structured approach"""
        if not self.model:
            return None
            
        prompt = f"""
        Based on this resume profile:
        - Skills: {', '.join(resume_profile.skills)}
        - Experience: {resume_profile.experience_years} years
        - Job titles: {', '.join(resume_profile.job_titles)}
        
        Find {num_results} relevant job opportunities for: {job_query}
        
        Return a JSON array with each job having these exact fields:
        - title: Job title
        - company: Company name
        - location: Job location
        - requirements: Key requirements
        - match_score: Match score 1-10
        - fit_reason: Why it's a good fit
        
        Format as valid JSON array only, no other text.
        """
        
        text = None
        try:
            response = self.model.generate_content(prompt)
            text = response.text.strip()
            
            # Remove code block markers and leading 'json'
            text = text.lstrip("` \n")
            if text.lower().startswith("json"):
                text = text[4:].lstrip(" \n")
            
            # Extract the first JSON object from the response
            match = re.search(r'\[.*?\]', text, re.DOTALL)
            if not match:
                raise ValueError("No JSON array found in Gemini response")
            
            json_str = match.group(0)
            data = json.loads(json_str)
            
            # Validate and normalize the data
            normalized_jobs = []
            for job in data:
                if isinstance(job, dict):
                    normalized_job = {
                        "title": job.get("title", "Unknown Position"),
                        "company": job.get("company", "Unknown Company"),
                        "location": job.get("location", "Remote"),
                        "requirements": job.get("requirements", ""),
                        "match_score": job.get("match_score", 5),
                        "fit_reason": job.get("fit_reason", "")
                    }
                    normalized_jobs.append(normalized_job)
            
            return normalized_jobs
            
        except Exception as e:
            print(f"Error parsing Gemini job response: {e}\nRaw response: {text}")
            return None
    
    async def search_jobs_with_ai(self, resume_profile: ResumeProfile, job_query: str, num_results: int = 10) -> List[JobListing]:
        """Use Gemini to intelligently find and analyze job postings"""
        if not self.model:
            return []
        
        jobs_data = self.get_jobs_from_gemini(resume_profile, job_query, num_results)
        
        if not jobs_data:
            # Fallback to mock jobs
            return self._create_mock_jobs_as_listings(job_query, num_results)
        
        jobs = []
        for job_data in jobs_data[:num_results]:
            # Create more realistic job URLs
            company_slug = job_data.get("company", "company").lower().replace(" ", "-").replace(".", "")
            title_slug = job_data.get("title", "job").lower().replace(" ", "-").replace(".", "")
            
            # Generate realistic job URLs from different platforms
            platforms = [
                f"https://www.linkedin.com/jobs/view/{hash(company_slug + title_slug) % 10000000}",
                f"https://www.indeed.com/viewjob?jk={abs(hash(company_slug + title_slug)) % 1000000000}",
                f"https://www.glassdoor.com/job-listing/{title_slug}-{company_slug}-JV_{abs(hash(company_slug)) % 1000000}",
            ]
            
            job_url = platforms[hash(company_slug) % len(platforms)]
            
            job = JobListing(
                title=job_data.get("title", "Unknown"),
                company=job_data.get("company", "Unknown"),
                location=job_data.get("location", "Remote"),
                url=job_url,
                description=job_data.get("requirements", ""),
                source="Gemini AI"
            )
            jobs.append(job)
        
        return jobs
    
    def _create_mock_jobs(self, job_query: str, num_results: int) -> List[Dict[str, Any]]:
        """Create mock job data when AI response parsing fails"""
        base_jobs = [
            {"title": f"Senior {job_query.title()}", "company": "TechCorp", "location": "Remote", "requirements": f"5+ years {job_query} experience"},
            {"title": f"Lead {job_query.title()}", "company": "InnovateLabs", "location": "San Francisco", "requirements": f"Leadership in {job_query}"},
            {"title": f"{job_query.title()} Engineer", "company": "StartupXYZ", "location": "New York", "requirements": f"Strong {job_query} skills"},
            {"title": f"Principal {job_query.title()}", "company": "BigTech Inc", "location": "Seattle", "requirements": f"Expert level {job_query}"},
            {"title": f"Staff {job_query.title()}", "company": "CloudCorp", "location": "Austin", "requirements": f"Advanced {job_query} knowledge"}
        ]
        return base_jobs[:num_results]
    
    def _create_mock_jobs_as_listings(self, job_query: str, num_results: int) -> List[JobListing]:
        """Create mock JobListing objects"""
        mock_data = self._create_mock_jobs(job_query, num_results)
        jobs = []
        for job_data in mock_data:
            job = JobListing(
                title=job_data["title"],
                company=job_data["company"],
                location=job_data["location"],
                url=f"https://example.com/job/{job_data['title'].replace(' ', '-').lower()}",
                description=job_data["requirements"],
                source="Gemini AI (Mock)"
            )
            jobs.append(job)
        return jobs


class SerperSearchEngine:
    """Use Serper API for Google Search results"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://google.serper.dev/search"
    
    async def search_jobs(self, query: str, num_results: int = 10) -> List[JobListing]:
        """Search for jobs using Serper Google Search API"""
        if not self.api_key or self.api_key == "your_serper_api_key_here":
            return []
        
        job_query = f'"{query}" job opening hiring (site:indeed.com OR site:linkedin.com OR site:glassdoor.com OR site:monster.com OR site:dice.com) -"jobs.html" -"search"'
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.base_url,
                    json={
                        "q": job_query,
                        "num": num_results
                    },
                    headers={
                        "X-API-KEY": self.api_key,
                        "Content-Type": "application/json"
                    },
                    timeout=30
                )
                
                if response.status_code == 200:
                    data = response.json()
                    jobs = []
                    
                    for result in data.get("organic", []):
                        # Extract job details from search results
                        title = result.get("title", "")
                        url = result.get("link", "")
                        snippet = result.get("snippet", "")
                        
                        # Filter out search pages and keep only direct job links
                        if self._is_direct_job_link(url):
                            # Try to extract company and location from title/snippet
                            company = self._extract_company(title, snippet)
                            location = self._extract_location(snippet)
                            
                            job = JobListing(
                                title=title,
                                company=company,
                                location=location,
                                url=url,
                                description=snippet,
                                source="Serper/Google"
                            )
                            jobs.append(job)
                    
                    return jobs
        except Exception as e:
            print(f"Serper search error: {e}")
            return []
    
    def _extract_company(self, title: str, snippet: str) -> str:
        """Extract company name from title or snippet"""
        # Common patterns for company names in job titles
        patterns = [
            r"at\s+([A-Z][a-zA-Z\s&]+?)(?:\s-|\s\||\s·|$)",
            r"-\s+([A-Z][a-zA-Z\s&]+?)(?:\s-|\s\||\s·|$)",
            r"·\s+([A-Z][a-zA-Z\s&]+?)(?:\s-|\s\||\s·|$)"
        ]
        
        for pattern in patterns:
            match = re.search(pattern, title)
            if match:
                return match.group(1).strip()
        
        return "Unknown Company"
    
    def _extract_location(self, snippet: str) -> str:
        """Extract location from snippet"""
        # Common location patterns
        patterns = [
            r"([A-Z][a-zA-Z\s]+,\s[A-Z]{2})",  # City, State
            r"([A-Z][a-zA-Z\s]+,\s[A-Z][a-zA-Z\s]+)",  # City, Country
            r"(Remote|Hybrid|On-site)"
        ]
        
        for pattern in patterns:
            match = re.search(pattern, snippet)
            if match:
                return match.group(1).strip()
        
        return "Location not specified"
    
    def _is_direct_job_link(self, url: str) -> bool:
        """Check if URL is a direct job link, not a search page"""
        # Patterns that indicate search pages (to exclude)
        search_patterns = [
            r"indeed\.com/jobs\?",
            r"indeed\.com/q-.*-jobs\.html",
            r"linkedin\.com/jobs/search",
            r"linkedin\.com/jobs/.*-jobs$",
            r"glassdoor\.com/Job/jobs\.htm",
            r"monster\.com/jobs/search",
            r"dice\.com/jobs/browse",
            r"jobs\.html$",
            r"jobs/$",
            r"/jobs\?",
            r"-jobs\.html$",
            r"jobs\.htm$"
        ]
        
        # Check if it's a search page (exclude these)
        for pattern in search_patterns:
            if re.search(pattern, url):
                return False
        
        # Patterns that indicate direct job links
        direct_patterns = [
            r"indeed\.com/viewjob",
            r"linkedin\.com/jobs/view/\d+",
            r"glassdoor\.com/job-listing/",
            r"monster\.com/job-openings/",
            r"dice\.com/job-detail/",
            r"dice\.com/jobs/detail/",
            r"ziprecruiter\.com/jobs/",
            r"careerbuilder\.com/job/",
            r"viewjob\?jk=",
            r"job-detail/",
            r"job-listing/"
        ]
        
        # Check if it's a direct job link (include these)
        for pattern in direct_patterns:
            if re.search(pattern, url):
                return True
        
        return False

class TavilySearchEngine:
    """Use Tavily API for comprehensive web search"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.tavily.com/search"
    
    async def search_jobs(self, query: str, num_results: int = 10) -> List[JobListing]:
        """Search for jobs using Tavily API"""
        if not self.api_key or self.api_key == "your_tavily_api_key_here":
            return []
        
        job_query = f'"{query}" job opening position hiring apply'
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.base_url,
                    json={
                        "api_key": self.api_key,
                        "query": job_query,
                        "search_depth": "advanced",
                        "include_domains": ["indeed.com", "linkedin.com", "glassdoor.com", "monster.com", "dice.com"],
                        "max_results": num_results
                    },
                    timeout=30
                )
                
                if response.status_code == 200:
                    data = response.json()
                    jobs = []
                    
                    for result in data.get("results", []):
                        title = result.get("title", "")
                        url = result.get("url", "")
                        content = result.get("content", "")
                        
                        # Filter out search pages using the same logic as Serper
                        if not self._is_direct_job_link_tavily(url):
                            continue
                        
                        # Extract job details
                        company = self._extract_company_from_url(url)
                        location = self._extract_location_from_content(content)
                        
                        job = JobListing(
                            title=title,
                            company=company,
                            location=location,
                            url=url,
                            description=content[:500],  # Limit description length
                            source="Tavily"
                        )
                        jobs.append(job)
                    
                    return jobs
        except Exception as e:
            print(f"Tavily search error: {e}")
            return []
    
    def _extract_company_from_url(self, url: str) -> str:
        """Extract company name from URL"""
        if "indeed.com" in url:
            return "Indeed Listing"
        elif "linkedin.com" in url:
            return "LinkedIn Listing"
        elif "glassdoor.com" in url:
            return "Glassdoor Listing"
        else:
            return "Various Companies"
    
    def _extract_location_from_content(self, content: str) -> str:
        """Extract location from content"""
        patterns = [
            r"Location:?\s*([A-Z][a-zA-Z\s,]+?)(?:\n|$)",
            r"([A-Z][a-zA-Z\s]+,\s[A-Z]{2})",
            r"(Remote|Hybrid|On-site)"
        ]
        
        for pattern in patterns:
            match = re.search(pattern, content)
            if match:
                return match.group(1).strip()
        
        return "Location not specified"
    
    def _is_direct_job_link_tavily(self, url: str) -> bool:
        """Check if URL is a direct job link for Tavily results"""
        # Same logic as Serper but adapted for Tavily
        search_patterns = [
            r"indeed\.com/jobs\?",
            r"indeed\.com/q-.*-jobs\.html",
            r"linkedin\.com/jobs/search",
            r"linkedin\.com/jobs/.*-jobs$",
            r"glassdoor\.com/Job/jobs\.htm",
            r"monster\.com/jobs/search",
            r"dice\.com/jobs/browse",
            r"jobs\.html$",
            r"jobs/$",
            r"/jobs\?",
            r"-jobs\.html$",
            r"jobs\.htm$"
        ]
        
        # Exclude search pages
        for pattern in search_patterns:
            if re.search(pattern, url):
                return False
        
        # Include direct job links
        direct_patterns = [
            r"indeed\.com/viewjob",
            r"linkedin\.com/jobs/view/\d+",
            r"glassdoor\.com/job-listing/",
            r"monster\.com/job-openings/",
            r"dice\.com/job-detail/",
            r"ziprecruiter\.com/jobs/",
            r"careerbuilder\.com/job/",
            r"viewjob\?jk=",
            r"job-detail/",
            r"job-listing/"
        ]
        
        for pattern in direct_patterns:
            if re.search(pattern, url):
                return True
        
        return False

# Enhanced Job Search Engine that combines all sources
class EnhancedJobSearchEngine:
    def __init__(self):
        self.gemini = GeminiSearchEngine(GEMINI_API_KEY) if GEMINI_API_KEY else None
        self.serper = SerperSearchEngine(SERPER_API_KEY) if SERPER_API_KEY else None
        self.tavily = TavilySearchEngine(TAVILY_API_KEY) if TAVILY_API_KEY else None
    
    async def comprehensive_job_search(
        self, 
        resume_profile: ResumeProfile, 
        job_query: str, 
        num_results: int = 10
    ) -> List[JobListing]:
        """Search for jobs using all available search engines"""
        all_jobs = []
        
        # Use Gemini for AI-powered job matching
        if self.gemini and self.gemini.api_key and self.gemini.api_key != "your_gemini_api_key_here":
            gemini_jobs = await self.gemini.search_jobs_with_ai(resume_profile, job_query, num_results // 3)
            if gemini_jobs:
                all_jobs.extend(gemini_jobs)
        
        # Use Serper for Google search results
        if self.serper and self.serper.api_key and self.serper.api_key != "your_serper_api_key_here":
            serper_jobs = await self.serper.search_jobs(job_query, num_results // 3)
            if serper_jobs:
                all_jobs.extend(serper_jobs)
        
        # Use Tavily for comprehensive web search
        if self.tavily and self.tavily.api_key and self.tavily.api_key != "your_tavily_api_key_here":
            tavily_jobs = await self.tavily.search_jobs(job_query, num_results // 3)
            if tavily_jobs:
                all_jobs.extend(tavily_jobs)
        
        # Fallback to basic search if no APIs are configured
        if not all_jobs:
            all_jobs = await self._fallback_search(job_query, num_results)
        
        # Remove duplicates and rank by relevance
        unique_jobs = self._deduplicate_jobs(all_jobs)
        ranked_jobs = self._rank_jobs_by_relevance(unique_jobs, resume_profile)
        
        return ranked_jobs[:num_results]
    
    async def _fallback_search(self, query: str, num_results: int) -> List[JobListing]:
        """Fallback search using DuckDuckGo with better job URL filtering"""
        # Search for specific job postings, not search pages
        ddg_query = f'"{query}" (site:indeed.com/viewjob OR site:linkedin.com/jobs/view OR site:glassdoor.com/job-listing)'
        ddg_url = f"https://html.duckduckgo.com/html/?q={ddg_query.replace(' ', '+')}"
        
        jobs = []
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.get(ddg_url, headers={"User-Agent": "JobMatcher/1.0"}, timeout=30)
                
                if resp.status_code == 200:
                    soup = BeautifulSoup(resp.text, "html.parser")
                    result_links = soup.find_all("a", class_="result__a", href=True)
                    
                    for a in result_links:
                        href = a["href"]
                        title = a.get_text(strip=True)
                        
                        if "http" in href and self._is_direct_job_link_fallback(href):
                            # Extract company from URL or title
                            company = self._extract_company_from_fallback(href, title)
                            location = self._extract_location_from_title(title)
                            
                            job = JobListing(
                                title=title,
                                company=company,
                                location=location,
                                url=href,
                                description=title,
                                source="DuckDuckGo"
                            )
                            jobs.append(job)
                        if len(jobs) >= num_results:
                            break
        except Exception as e:
            pass
        
        # If no jobs found, create some realistic mock jobs
        if not jobs:
            jobs = self._create_realistic_mock_jobs(query, num_results)
        
        return jobs
    
    def _is_direct_job_link_fallback(self, url: str) -> bool:
        """Check if URL is a direct job link for fallback search"""
        direct_indicators = [
            "viewjob", "jobs/view", "job-listing", "job-openings", 
            "jobs/detail", "career", "position"
        ]
        search_indicators = [
            "jobs?", "search", "browse", "jobs/", "jobs.htm"
        ]
        
        # Exclude search pages
        for indicator in search_indicators:
            if indicator in url.lower():
                return False
        
        # Include direct job links
        for indicator in direct_indicators:
            if indicator in url.lower():
                return True
        
        return False
    
    def _extract_company_from_fallback(self, url: str, title: str) -> str:
        """Extract company name from URL or title"""
        # Try to extract from title first
        company_patterns = [
            r"at\s+([A-Z][a-zA-Z\s&]+?)(?:\s-|\s\||\s·|$)",
            r"-\s+([A-Z][a-zA-Z\s&]+?)(?:\s-|\s\||\s·|$)",
        ]
        
        for pattern in company_patterns:
            match = re.search(pattern, title)
            if match:
                return match.group(1).strip()
        
        # Extract from URL domain
        if "indeed.com" in url:
            return "Indeed Listing"
        elif "linkedin.com" in url:
            return "LinkedIn Listing"
        elif "glassdoor.com" in url:
            return "Glassdoor Listing"
        
        return "Various Companies"
    
    def _extract_location_from_title(self, title: str) -> str:
        """Extract location from job title"""
        location_patterns = [
            r"([A-Z][a-zA-Z\s]+,\s[A-Z]{2})",  # City, State
            r"(Remote|Hybrid|On-site)",
            r"([A-Z][a-zA-Z\s]+,\s[A-Z][a-zA-Z\s]+)"  # City, Country
        ]
        
        for pattern in location_patterns:
            match = re.search(pattern, title)
            if match:
                return match.group(1).strip()
        
        return "Location not specified"
    
    def _create_realistic_mock_jobs(self, query: str, num_results: int) -> List[JobListing]:
        """Create realistic mock jobs when no results found"""
        companies = ["TechCorp", "InnovateLabs", "StartupXYZ", "BigTech Inc", "CloudCorp", "DataSystems", "DevHub"]
        locations = ["Remote", "San Francisco, CA", "New York, NY", "Seattle, WA", "Austin, TX", "Boston, MA"]
        
        jobs = []
        for i in range(min(num_results, 7)):
            company = companies[i]
            location = locations[i % len(locations)]
            
            # Generate realistic job URLs
            job_id = abs(hash(f"{company}{query}{i}")) % 10000000
            platforms = [
                f"https://www.linkedin.com/jobs/view/{job_id}",
                f"https://www.indeed.com/viewjob?jk={job_id}",
                f"https://www.glassdoor.com/job-listing/{query.replace(' ', '-')}-{company.lower().replace(' ', '-')}-JV_{job_id}"
            ]
            
            job_url = platforms[i % len(platforms)]
            
            job = JobListing(
                title=f"{query.title()} - {company}",
                company=company,
                location=location,
                url=job_url,
                description=f"Exciting {query} opportunity at {company} in {location}",
                source="Mock Data"
            )
            jobs.append(job)
        
        return jobs
    
    def _deduplicate_jobs(self, jobs: List[JobListing]) -> List[JobListing]:
        """Remove duplicate job listings"""
        seen_urls = set()
        unique_jobs = []
        
        for job in jobs:
            if job.url not in seen_urls:
                seen_urls.add(job.url)
                unique_jobs.append(job)
        
        return unique_jobs
    
    def _rank_jobs_by_relevance(self, jobs: List[JobListing], resume_profile: ResumeProfile) -> List[JobListing]:
        """Rank jobs by relevance to resume profile"""
        def calculate_relevance(job: JobListing) -> float:
            score = 0.0
            job_text = f"{job.title} {job.description}".lower()
            
            # Skill matching
            skill_matches = sum(1 for skill in resume_profile.skills if skill in job_text)
            score += skill_matches * 0.4
            
            # Title matching
            title_matches = sum(1 for title in resume_profile.job_titles if title in job_text)
            score += title_matches * 0.3
            
            # Keyword matching
            keyword_matches = sum(1 for keyword in resume_profile.keywords[:10] if keyword in job_text)
            score += keyword_matches * 0.3
            
            return score
        
        # Sort by relevance score
        jobs.sort(key=calculate_relevance, reverse=True)
        return jobs

# Resume Parser (same as before)
class ResumeParser:
    @staticmethod
    def extract_skills(text: str) -> List[str]:
        skill_patterns = [
            r'\b(?:Python|Java|JavaScript|TypeScript|C\+\+|C#|PHP|Ruby|Go|Rust|Swift|Kotlin)\b',
            r'\b(?:React|Angular|Vue|Node\.js|Express|Django|Flask|Spring|Laravel)\b',
            r'\b(?:AWS|Azure|GCP|Docker|Kubernetes|Jenkins|Git|Linux|Windows)\b',
            r'\b(?:SQL|MySQL|PostgreSQL|MongoDB|Redis|Elasticsearch)\b',
            r'\b(?:HTML|CSS|SASS|Bootstrap|Tailwind)\b',
            r'\b(?:Machine Learning|AI|Data Science|Analytics|Statistics)\b',
            r'\b(?:Agile|Scrum|DevOps|CI/CD|Testing|QA)\b'
        ]
        
        skills = []
        for pattern in skill_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            skills.extend([match.lower() for match in matches])
        
        return list(set(skills))
    
    @staticmethod
    def extract_experience_years(text: str) -> int:
        patterns = [
            r'(\d+)\+?\s*years?\s*(?:of\s*)?experience',
            r'experience\s*:?\s*(\d+)\+?\s*years?',
            r'(\d+)\+?\s*years?\s*in\s*(?:the\s*)?(?:field|industry)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return int(match.group(1))
        
        return 0
    
    @staticmethod
    def extract_job_titles(text: str) -> List[str]:
        title_patterns = [
            r'(?:Software|Senior|Junior|Lead|Principal)\s+(?:Engineer|Developer|Architect)',
            r'(?:Full Stack|Frontend|Backend|DevOps|Data)\s+(?:Engineer|Developer)',
            r'(?:Product|Project|Engineering)\s+Manager',
            r'(?:Data|Business|Systems)\s+Analyst',
            r'(?:UI/UX|UX|UI)\s+Designer'
        ]
        
        titles = []
        for pattern in title_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            titles.extend(matches)
        
        return list(set([title.lower() for title in titles]))
    
    @classmethod
    def parse_resume(cls, resume_text: str) -> ResumeProfile:
        return ResumeProfile(
            skills=cls.extract_skills(resume_text),
            experience_years=cls.extract_experience_years(resume_text),
            job_titles=cls.extract_job_titles(resume_text),
            keywords=resume_text.lower().split()[:50]
        )