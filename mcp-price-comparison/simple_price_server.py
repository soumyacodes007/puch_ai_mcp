#!/usr/bin/env python3
"""
Simple Price Comparison MCP Server - Fixed for Puch AI
"""

import asyncio
import os
import re
from typing import Annotated
from pydantic import Field
import httpx
from dotenv import load_dotenv

# FastMCP imports
from fastmcp import FastMCP

# Load environment variables
load_dotenv()

# Configuration
AUTH_TOKEN = os.environ.get("AUTH_TOKEN")
USER_PHONE_NUMBER = os.environ.get("MY_NUMBER")
SERPER_API_KEY = os.environ.get("SERPER_API_KEY")

print(f"[Startup] User Phone: {USER_PHONE_NUMBER}")
print(f"[Startup] Serper API: {'✓' if SERPER_API_KEY else '✗'}")

# Validation
assert USER_PHONE_NUMBER is not None, "MY_NUMBER is required"
assert SERPER_API_KEY is not None, "SERPER_API_KEY is required"

# --- Simple MCP Server (No Auth for testing) ---
mcp = FastMCP("Simple Price Comparison Server")

@mcp.tool
async def validate() -> str:
    """Return the server owner's phone number for validation."""
    number = str(USER_PHONE_NUMBER or "").strip()
    number = re.sub(r"[^\d]", "", number)
    if not number.startswith("91") and len(number) == 10:
        number = "91" + number
    return number

@mcp.tool(description="Search and compare prices for products across multiple platforms")
async def search_prices(
    product: Annotated[str, Field(description="Product to search for, e.g., 'iPhone 15', 'coca cola 500ml'")]
) -> str:
    """Search for product prices across multiple e-commerce platforms"""
    
    try:
        print(f"🔍 Searching for: {product}")
        
        # Call Serper API
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(
                "https://google.serper.dev/shopping",
                headers={
                    "X-API-KEY": SERPER_API_KEY,
                    "Content-Type": "application/json"
                },
                json={
                    "q": product,
                    "gl": "in",
                    "hl": "en"
                }
            )
            
            if response.status_code != 200:
                return f"❌ Search failed: API returned status {response.status_code}"
            
            data = response.json()
            items = data.get("shopping", [])
            
            if not items:
                return f"❌ No results found for '{product}'"
            
            # Format results
            result_text = f"🛒 **Price Results for: {product}**\n\n"
            
            # Filter for allowed platforms
            allowed_platforms = {
                "amazon", "blinkit", "zepto", "swiggy", "instamart", 
                "jiomart", "bigbasket"
            }
            
            filtered_items = []
            for item in items[:20]:
                source = (item.get("source", "") or "").lower()
                link = (item.get("link", "") or "").lower()
                
                if any(platform in source or platform in link for platform in allowed_platforms):
                    filtered_items.append(item)
            
            if not filtered_items:
                return f"❌ No results found on supported platforms (Amazon, Blinkit, Zepto, Swiggy Instamart, JioMart, BigBasket) for '{product}'"
            
            # Sort by price if possible
            def extract_price(price_str):
                if not price_str:
                    return float('inf')
                try:
                    cleaned = re.sub(r'[^\d.]', '', str(price_str))
                    return float(cleaned) if cleaned else float('inf')
                except:
                    return float('inf')
            
            filtered_items.sort(key=lambda x: extract_price(x.get("price", "")))
            
            # Format top results
            for i, item in enumerate(filtered_items[:8], 1):
                title = item.get("title", "Product")[:60]
                price = item.get("price", "Price not available")
                source = item.get("source", "Unknown")
                link = item.get("link", "")
                
                result_text += f"**{i}. {source}** - {price}\n"
                result_text += f"   {title}...\n"
                if link:
                    result_text += f"   🔗 {link}\n"
                result_text += "\n"
            
            # Add summary
            prices = [extract_price(item.get("price", "")) for item in filtered_items if extract_price(item.get("price", "")) != float('inf')]
            
            if prices:
                min_price = min(prices)
                max_price = max(prices)
                avg_price = sum(prices) / len(prices)
                
                result_text += f"📊 **Price Summary:**\n"
                result_text += f"   • Lowest: ₹{min_price:,.0f}\n"
                result_text += f"   • Highest: ₹{max_price:,.0f}\n"
                result_text += f"   • Average: ₹{avg_price:,.0f}\n"
                result_text += f"   • Potential Savings: ₹{max_price - min_price:,.0f}\n"
            
            return result_text
            
    except Exception as e:
        error_msg = f"❌ Search error: {str(e)}"
        print(error_msg)
        return error_msg

@mcp.tool(description="Test if the server is working")
async def test_server() -> str:
    """Simple test to verify server is responding"""
    return "✅ Server is working! Ready to search prices."

# --- Run Server ---
async def main():
    port = int(os.environ.get("PORT", 8086))
    print(f"🚀 Starting Simple Price Comparison Server on http://0.0.0.0:{port}")
    print("🛒 Available tools:")
    print("   • validate - Server validation")
    print("   • search_prices - Search product prices")
    print("   • test_server - Test server connection")
    
    await mcp.run_async("streamable-http", host="0.0.0.0", port=port)

if __name__ == "__main__":
    asyncio.run(main())