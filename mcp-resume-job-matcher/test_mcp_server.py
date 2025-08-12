#!/usr/bin/env python3
"""
Test the MCP server functionality directly
"""

import asyncio
import json
from enhanced_resume_matcher import mcp, search_engine

# Test resume
TEST_RESUME = """
John Smith
Senior Full Stack Developer

EXPERIENCE:
Senior Full Stack Developer at TechCorp (2021-2024) - 3 years
- Built React applications with TypeScript
- Developed Python APIs using FastAPI and Django
- Worked with PostgreSQL and MongoDB
- Deployed on AWS using Docker and Kubernetes

SKILLS:
Python, JavaScript, TypeScript, React, Node.js, FastAPI, Django, 
PostgreSQL, MongoDB, AWS, Docker, Kubernetes, Git

EDUCATION:
BS Computer Science, MIT (2017-2021)
"""

async def test_parse_resume():
    """Test the parse_resume tool"""
    print("📄 Testing parse_resume tool...")
    try:
        result = await mcp.call_tool("parse_resume", {"resume_text": TEST_RESUME})
        print("✅ Parse resume result:")
        print(result[:300] + "..." if len(result) > 300 else result)
        return True
    except Exception as e:
        print(f"❌ Parse resume failed: {e}")
        return False

async def test_enhanced_job_search():
    """Test the enhanced_job_search tool"""
    print("\n🔍 Testing enhanced_job_search tool...")
    try:
        result = await mcp.call_tool("enhanced_job_search", {
            "resume_text": TEST_RESUME,
            "job_query": "senior python developer",
            "num_results": 5
        })
        print("✅ Enhanced job search result:")
        print(result[:500] + "..." if len(result) > 500 else result)
        return True
    except Exception as e:
        print(f"❌ Enhanced job search failed: {e}")
        return False

async def test_ai_job_recommendations():
    """Test the ai_job_recommendations tool"""
    print("\n🤖 Testing ai_job_recommendations tool...")
    try:
        result = await mcp.call_tool("ai_job_recommendations", {
            "resume_text": TEST_RESUME,
            "career_goal": "senior full stack developer",
            "num_results": 5
        })
        print("✅ AI job recommendations result:")
        print(result[:500] + "..." if len(result) > 500 else result)
        return True
    except Exception as e:
        print(f"❌ AI job recommendations failed: {e}")
        return False

async def test_search_status():
    """Test the search_status tool"""
    print("\n🔍 Testing search_status tool...")
    try:
        result = await mcp.call_tool("search_status", {})
        print("✅ Search status result:")
        print(result)
        return True
    except Exception as e:
        print(f"❌ Search status failed: {e}")
        return False

async def test_analyze_job_fit():
    """Test the analyze_job_fit tool"""
    print("\n🎯 Testing analyze_job_fit tool...")
    
    job_description = """
    Senior Full Stack Developer - Remote
    
    We are looking for a Senior Full Stack Developer with:
    - 5+ years experience with Python and JavaScript
    - Strong React and TypeScript skills
    - Experience with FastAPI or Django
    - AWS cloud experience
    - Docker and Kubernetes knowledge
    
    Responsibilities:
    - Build scalable web applications
    - Design and implement APIs
    - Work with cross-functional teams
    - Mentor junior developers
    """
    
    try:
        result = await mcp.call_tool("analyze_job_fit", {
            "resume_text": TEST_RESUME,
            "job_description": job_description,
            "job_title": "Senior Full Stack Developer",
            "company_name": "TechCorp"
        })
        print("✅ Analyze job fit result:")
        print(result[:500] + "..." if len(result) > 500 else result)
        return True
    except Exception as e:
        print(f"❌ Analyze job fit failed: {e}")
        return False

async def test_validate():
    """Test the validate tool (required by Puch)"""
    print("\n✅ Testing validate tool...")
    try:
        result = await mcp.call_tool("validate", {})
        print(f"✅ Validate result: {result}")
        return True
    except Exception as e:
        print(f"❌ Validate failed: {e}")
        return False

async def main():
    """Run all MCP tool tests"""
    print("🚀 MCP Server Tool Tests")
    print("=" * 50)
    
    # Test all tools
    tests = [
        ("validate", test_validate),
        ("parse_resume", test_parse_resume),
        ("search_status", test_search_status),
        ("enhanced_job_search", test_enhanced_job_search),
        ("ai_job_recommendations", test_ai_job_recommendations),
        ("analyze_job_fit", test_analyze_job_fit),
    ]
    
    results = {}
    for test_name, test_func in tests:
        results[test_name] = await test_func()
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 MCP TOOL TEST RESULTS")
    print("=" * 50)
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"   {test_name}: {status}")
    
    print(f"\n🎯 Overall Score: {passed}/{total} tools working ({passed/total*100:.1f}%)")
    
    if passed == total:
        print("🎉 All MCP tools are working perfectly!")
        print("✅ Your server is ready for production use!")
    elif passed >= total * 0.8:
        print("✅ Most tools are working well!")
        print("⚠️ Check the failed tools for any configuration issues.")
    else:
        print("⚠️ Several tools failed. Check your setup.")
    
    print(f"\n🚀 To start the server:")
    print("   uv run python enhanced_resume_matcher.py")
    print(f"\n🔗 Server will be available at:")
    print("   http://localhost:8089/mcp/")

if __name__ == "__main__":
    asyncio.run(main())