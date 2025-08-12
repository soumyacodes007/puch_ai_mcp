#!/usr/bin/env python3
"""
Real API Test for Enhanced Resume Job Matcher
Tests Gemini AI, Serper, and Tavily APIs with actual resume data
"""

import asyncio
import json
import os
from dotenv import load_dotenv
from enhanced_job_search import EnhancedJobSearchEngine, ResumeParser, GeminiSearchEngine, SerperSearchEngine, TavilySearchEngine

# Load environment variables
load_dotenv()

# Test resume data
TEST_RESUME = """
Alex Chen
Senior Software Engineer

PROFESSIONAL EXPERIENCE:
Senior Software Engineer at TechCorp (2022-2024) - 2 years
- Developed scalable microservices using Python, FastAPI, and Docker
- Built React frontend applications with TypeScript and Redux
- Implemented CI/CD pipelines using GitHub Actions and AWS
- Led team of 4 engineers in agile development process
- Reduced API response time by 60% through optimization

Software Engineer at StartupInc (2020-2022) - 2 years
- Built full-stack web applications using Node.js and React
- Worked with PostgreSQL and MongoDB databases
- Implemented authentication systems using JWT and OAuth
- Deployed applications on AWS EC2 and Lambda

TECHNICAL SKILLS:
- Languages: Python, JavaScript, TypeScript, Java, Go
- Frontend: React, Vue.js, HTML5, CSS3, Tailwind CSS
- Backend: FastAPI, Node.js, Express, Django, Spring Boot
- Cloud: AWS (EC2, Lambda, S3, RDS), Docker, Kubernetes
- Databases: PostgreSQL, MongoDB, Redis, MySQL
- Tools: Git, GitHub Actions, Jenkins, Terraform

EDUCATION:
Bachelor of Science in Computer Science
University of California, Berkeley (2016-2020)

CERTIFICATIONS:
- AWS Certified Solutions Architect - Associate
- Certified Kubernetes Administrator (CKA)
"""

async def test_gemini_api():
    """Test Gemini AI API directly"""
    print("🤖 Testing Gemini AI API...")
    print("=" * 50)
    
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key or api_key == "your_gemini_api_key_here":
        print("❌ Gemini API key not configured")
        return False
    
    try:
        gemini = GeminiSearchEngine(api_key)
        if not gemini.model:
            print("❌ Gemini model initialization failed")
            return False
        
        profile = ResumeParser.parse_resume(TEST_RESUME)
        print(f"📋 Resume parsed: {len(profile.skills)} skills, {profile.experience_years} years exp")
        
        # Test job recommendations
        jobs_data = gemini.get_jobs_from_gemini(profile, "senior python developer remote", 5)
        
        if jobs_data:
            print(f"✅ Gemini returned {len(jobs_data)} job recommendations")
            for i, job in enumerate(jobs_data[:3], 1):
                print(f"   {i}. {job.get('title', 'N/A')} at {job.get('company', 'N/A')}")
                print(f"      Location: {job.get('location', 'N/A')}")
                print(f"      Match Score: {job.get('match_score', 'N/A')}/10")
            return True
        else:
            print("❌ Gemini returned no job data")
            return False
            
    except Exception as e:
        print(f"❌ Gemini API test failed: {e}")
        return False

async def test_serper_api():
    """Test Serper API directly"""
    print("\n🔍 Testing Serper API...")
    print("=" * 50)
    
    api_key = os.environ.get("SERPER_API_KEY")
    if not api_key or api_key == "your_serper_api_key_here":
        print("❌ Serper API key not configured")
        return False
    
    try:
        serper = SerperSearchEngine(api_key)
        jobs = await serper.search_jobs("senior python developer remote", 5)
        
        if jobs:
            print(f"✅ Serper returned {len(jobs)} job listings")
            for i, job in enumerate(jobs[:3], 1):
                print(f"   {i}. {job.title}")
                print(f"      Company: {job.company}")
                print(f"      Location: {job.location}")
                print(f"      URL: {job.url}")
                print(f"      Source: {job.source}")
            return True
        else:
            print("❌ Serper returned no jobs")
            return False
            
    except Exception as e:
        print(f"❌ Serper API test failed: {e}")
        return False

async def test_tavily_api():
    """Test Tavily API directly"""
    print("\n🌐 Testing Tavily API...")
    print("=" * 50)
    
    api_key = os.environ.get("TAVILY_API_KEY")
    if not api_key or api_key == "your_tavily_api_key_here":
        print("❌ Tavily API key not configured")
        return False
    
    try:
        tavily = TavilySearchEngine(api_key)
        jobs = await tavily.search_jobs("senior python developer remote", 5)
        
        if jobs:
            print(f"✅ Tavily returned {len(jobs)} job listings")
            for i, job in enumerate(jobs[:3], 1):
                print(f"   {i}. {job.title}")
                print(f"      Company: {job.company}")
                print(f"      Location: {job.location}")
                print(f"      URL: {job.url}")
                print(f"      Source: {job.source}")
            return True
        else:
            print("❌ Tavily returned no jobs")
            return False
            
    except Exception as e:
        print(f"❌ Tavily API test failed: {e}")
        return False

async def test_comprehensive_search():
    """Test the comprehensive search that combines all APIs"""
    print("\n🎯 Testing Comprehensive Search...")
    print("=" * 50)
    
    try:
        search_engine = EnhancedJobSearchEngine()
        profile = ResumeParser.parse_resume(TEST_RESUME)
        
        print(f"📋 Testing with profile: {len(profile.skills)} skills, {profile.experience_years} years")
        print("🔍 Searching for: 'senior python developer remote'")
        
        jobs = await search_engine.comprehensive_job_search(
            profile, 
            "senior python developer remote", 
            10
        )
        
        if jobs:
            print(f"✅ Comprehensive search returned {len(jobs)} total jobs")
            
            # Group by source
            sources = {}
            for job in jobs:
                source = job.source
                if source not in sources:
                    sources[source] = []
                sources[source].append(job)
            
            print("\n📊 Results by source:")
            for source, source_jobs in sources.items():
                print(f"   {source}: {len(source_jobs)} jobs")
            
            print("\n🏆 Top 5 Results:")
            for i, job in enumerate(jobs[:5], 1):
                print(f"   {i}. {job.title}")
                print(f"      🏢 {job.company} | 📍 {job.location}")
                print(f"      🔗 {job.url}")
                print(f"      📝 {job.description[:80]}..." if job.description else "")
                print()
            
            return True
        else:
            print("❌ Comprehensive search returned no jobs")
            return False
            
    except Exception as e:
        print(f"❌ Comprehensive search test failed: {e}")
        return False

async def test_job_url_quality():
    """Test the quality of job URLs returned"""
    print("\n🔗 Testing Job URL Quality...")
    print("=" * 50)
    
    try:
        search_engine = EnhancedJobSearchEngine()
        profile = ResumeParser.parse_resume(TEST_RESUME)
        
        jobs = await search_engine.comprehensive_job_search(
            profile, 
            "software engineer python", 
            15
        )
        
        if not jobs:
            print("❌ No jobs to test URLs")
            return False
        
        # Analyze URL patterns
        direct_job_urls = 0
        search_page_urls = 0
        mock_urls = 0
        
        print("🔍 Analyzing URL patterns:")
        
        for job in jobs:
            url = job.url.lower()
            
            # Check for direct job URLs
            if any(pattern in url for pattern in [
                'viewjob', 'jobs/view/', 'job-listing', 'jobs/detail', 'career'
            ]):
                direct_job_urls += 1
                print(f"✅ Direct: {job.title[:40]}... -> {job.url}")
            
            # Check for search pages (bad)
            elif any(pattern in url for pattern in [
                'jobs?', 'search', 'browse', 'jobs.htm'
            ]):
                search_page_urls += 1
                print(f"❌ Search: {job.title[:40]}... -> {job.url}")
            
            # Check for mock/example URLs
            elif 'example.com' in url or 'linkedin.com/jobs/view/' in url:
                mock_urls += 1
                print(f"🔄 Mock: {job.title[:40]}... -> {job.url}")
            
            else:
                print(f"❓ Other: {job.title[:40]}... -> {job.url}")
        
        print(f"\n📊 URL Quality Summary:")
        print(f"   ✅ Direct job URLs: {direct_job_urls}")
        print(f"   ❌ Search page URLs: {search_page_urls}")
        print(f"   🔄 Mock URLs: {mock_urls}")
        print(f"   📊 Total analyzed: {len(jobs)}")
        
        quality_score = (direct_job_urls + mock_urls) / len(jobs) * 100
        print(f"   🎯 Quality Score: {quality_score:.1f}%")
        
        return quality_score > 70  # 70% or higher is good
        
    except Exception as e:
        print(f"❌ URL quality test failed: {e}")
        return False

async def test_resume_parsing():
    """Test resume parsing accuracy"""
    print("\n📄 Testing Resume Parsing...")
    print("=" * 50)
    
    try:
        profile = ResumeParser.parse_resume(TEST_RESUME)
        
        print("✅ Resume parsing results:")
        print(f"   📊 Skills detected: {len(profile.skills)}")
        print(f"   💼 Experience years: {profile.experience_years}")
        print(f"   🎯 Job titles: {profile.job_titles}")
        
        # Check for expected skills
        expected_skills = ['python', 'javascript', 'react', 'aws', 'docker']
        found_skills = [skill for skill in expected_skills if skill in profile.skills]
        
        print(f"\n🔍 Expected skills found: {len(found_skills)}/{len(expected_skills)}")
        print(f"   Found: {found_skills}")
        print(f"   Missing: {[skill for skill in expected_skills if skill not in found_skills]}")
        
        # Show top skills
        print(f"\n🏆 Top 10 skills: {profile.skills[:10]}")
        
        return len(found_skills) >= 3  # At least 3 expected skills found
        
    except Exception as e:
        print(f"❌ Resume parsing test failed: {e}")
        return False

async def main():
    """Run all API tests"""
    print("🚀 Real API Test Suite for Resume Job Matcher")
    print("=" * 70)
    
    # Check environment
    print("🔧 Environment Check:")
    gemini_key = os.environ.get("GEMINI_API_KEY", "")
    serper_key = os.environ.get("SERPER_API_KEY", "")
    tavily_key = os.environ.get("TAVILY_API_KEY", "")
    
    print(f"   Gemini API: {'✅ Set' if gemini_key and gemini_key != 'your_gemini_api_key_here' else '❌ Not set'}")
    print(f"   Serper API: {'✅ Set' if serper_key and serper_key != 'your_serper_api_key_here' else '❌ Not set'}")
    print(f"   Tavily API: {'✅ Set' if tavily_key and tavily_key != 'your_tavily_api_key_here' else '❌ Not set'}")
    print()
    
    # Run tests
    test_results = {}
    
    # Test resume parsing first
    test_results['resume_parsing'] = await test_resume_parsing()
    
    # Test individual APIs
    test_results['gemini'] = await test_gemini_api()
    test_results['serper'] = await test_serper_api()
    test_results['tavily'] = await test_tavily_api()
    
    # Test comprehensive search
    test_results['comprehensive'] = await test_comprehensive_search()
    
    # Test URL quality
    test_results['url_quality'] = await test_job_url_quality()
    
    # Summary
    print("\n" + "=" * 70)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 70)
    
    passed = sum(test_results.values())
    total = len(test_results)
    
    for test_name, result in test_results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"   {test_name.replace('_', ' ').title()}: {status}")
    
    print(f"\n🎯 Overall Score: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
    
    if passed == total:
        print("🎉 All tests passed! Your resume job matcher is working perfectly!")
    elif passed >= total * 0.7:
        print("✅ Most tests passed! Your setup is working well.")
    else:
        print("⚠️ Some tests failed. Check your API configurations.")
    
    print("\n💡 Next steps:")
    if not test_results['gemini']:
        print("   - Check your GEMINI_API_KEY configuration")
    if not test_results['serper']:
        print("   - Check your SERPER_API_KEY configuration")
    if not test_results['tavily']:
        print("   - Check your TAVILY_API_KEY configuration")
    if not test_results['url_quality']:
        print("   - URL filtering needs improvement")
    
    print("   - Run the MCP server: uv run python enhanced_resume_matcher.py")
    print("   - Test with Puch AI or your MCP client")

if __name__ == "__main__":
    asyncio.run(main())