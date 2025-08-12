#!/usr/bin/env python3
"""
Test script for price comparison functionality
"""

import asyncio
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import our price analyzer
import sys
sys.path.append('.')
from compare_price import SmartPriceAnalyzer

async def test_serper_api():
    """Test the Serper API connection"""
    print("🧪 Testing Serper API connection...")
    
    SERPER_API_KEY = os.environ.get("SERPER_API_KEY")
    if not SERPER_API_KEY:
        print("❌ SERPER_API_KEY not found in environment")
        return False
    
    print(f"✅ SERPER_API_KEY found: {SERPER_API_KEY[:10]}...")
    
    try:
        # Test with a simple query
        results = await SmartPriceAnalyzer.search_via_serper_shopping("coca cola")
        
        if not results:
            print("❌ No results returned from Serper API")
            return False
        
        print(f"✅ Serper API working! Found {len(results)} results")
        
        # Show first few results
        for i, result in enumerate(results[:3], 1):
            print(f"   {i}. {result.platform_name} - {result.price_text}")
            print(f"      {result.product_title[:60]}...")
        
        return True
        
    except Exception as e:
        print(f"❌ Serper API test failed: {e}")
        return False

async def test_price_analysis():
    """Test the full price analysis"""
    print("\n🧪 Testing price analysis...")
    
    try:
        result = await SmartPriceAnalyzer.enhanced_price_analysis("coca cola 500ml")
        
        print(f"✅ Price analysis completed!")
        print(f"   Query: {result.search_query}")
        print(f"   Results found: {len(result.product_results)}")
        print(f"   Summary: {result.comparison_summary}")
        
        if result.best_deals:
            print("   Best deals:")
            for deal in result.best_deals[:3]:
                print(f"     • {deal}")
        
        if result.price_analytics:
            analytics = result.price_analytics
            print(f"   Price range: ₹{analytics.lowest_price:,.0f} - ₹{analytics.highest_price:,.0f}")
            print(f"   Average: ₹{analytics.average_price:,.0f}")
        
        return True
        
    except Exception as e:
        print(f"❌ Price analysis test failed: {e}")
        return False

async def test_chart_creation():
    """Test chart creation"""
    print("\n🧪 Testing chart creation...")
    
    try:
        # Get some price data first
        result = await SmartPriceAnalyzer.enhanced_price_analysis("coca cola")
        
        if not result.product_results:
            print("❌ No price data to create chart")
            return False
        
        # Try to create chart
        chart_base64 = SmartPriceAnalyzer.create_price_chart(result.product_results, "coca cola")
        
        if chart_base64:
            print(f"✅ Chart created successfully! ({len(chart_base64)} characters)")
            return True
        else:
            print("❌ Chart creation failed - insufficient data")
            return False
        
    except Exception as e:
        print(f"❌ Chart creation test failed: {e}")
        return False

async def main():
    """Run all tests"""
    print("🚀 Starting Price Comparison Tests\n")
    
    tests = [
        ("Serper API", test_serper_api),
        ("Price Analysis", test_price_analysis),
        ("Chart Creation", test_chart_creation)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"{'='*50}")
        success = await test_func()
        results.append((test_name, success))
        print()
    
    print(f"{'='*50}")
    print("📊 Test Results Summary:")
    
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"   {test_name}: {status}")
    
    all_passed = all(success for _, success in results)
    
    if all_passed:
        print("\n🎉 All tests passed! The price comparison server should work correctly.")
    else:
        print("\n⚠️  Some tests failed. Check the errors above.")
    
    return all_passed

if __name__ == "__main__":
    asyncio.run(main())