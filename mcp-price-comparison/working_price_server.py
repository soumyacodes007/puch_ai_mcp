import asyncio
import json
import os
import re
from datetime import datetime
from typing import Annotated
from dotenv import load_dotenv

from fastmcp import FastMCP
from fastmcp.server.auth.providers.bearer import BearerAuthProvider, RSAKeyPair
from mcp.server.auth.provider import AccessToken
from mcp import ErrorData, McpError
from mcp.types import TextContent, INTERNAL_ERROR
from pydantic import Field
import httpx

# --- Load environment variables ---
load_dotenv()

TOKEN = os.environ.get("AUTH_TOKEN")
MY_NUMBER = os.environ.get("MY_NUMBER")
SERPER_API_KEY = os.environ.get("SERPER_API_KEY")

assert TOKEN is not None, "Please set AUTH_TOKEN in your .env file"
assert MY_NUMBER is not None, "Please set MY_NUMBER in your .env file"
assert SERPER_API_KEY is not None, "Please set SERPER_API_KEY in your .env file"

# --- Auth Provider ---
class SimpleBearerAuthProvider(BearerAuthProvider):
    def __init__(self, token: str):
        k = RSAKeyPair.generate()
        super().__init__(public_key=k.public_key, jwks_uri=None, issuer=None, audience=None)
        self.token = token

    async def load_access_token(self, token: str) -> AccessToken | None:
        if token == self.token:
            return AccessToken(
                token=token,
                client_id="price-client",
                scopes=["*"],
                expires_at=None,
            )
        return None

# --- MCP Server Setup ---
mcp = FastMCP(
    "Price Comparison MCP Server",
    auth=SimpleBearerAuthProvider(TOKEN),
)

# --- Tool: validate (required by Puch) ---
@mcp.tool
async def validate() -> str:
    return MY_NUMBER

# --- Simple Price Search Tool ---
@mcp.tool
async def price_search(
    puch_user_id: Annotated[str, Field(description="Puch User Unique Identifier")],
    product: Annotated[str, Field(description="Product to search prices for")]
) -> list[TextContent]:
    """Search for product prices across e-commerce platforms"""
    try:
        print(f"🔍 Searching for: {product}")
        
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
                raise McpError(ErrorData(
                    code=INTERNAL_ERROR,
                    message=f"Search API failed: {response.status_code}"
                ))
            
            data = response.json()
            items = data.get("shopping", [])
            
            if not items:
                result = {
                    "status": "no_results",
                    "product": product,
                    "message": f"No results found for '{product}'"
                }
                return [TextContent(type="text", text=json.dumps(result))]
            
            # Filter for allowed platforms
            allowed = ["amazon", "blinkit", "zepto", "swiggy", "instamart", "jiomart", "bigbasket"]
            filtered_items = []
            
            for item in items[:15]:
                source = (item.get("source", "") or "").lower()
                link = (item.get("link", "") or "").lower()
                
                if any(platform in source or platform in link for platform in allowed):
                    filtered_items.append({
                        "platform": item.get("source", "Unknown"),
                        "title": item.get("title", "Product")[:80],
                        "price": item.get("price", "Price not available"),
                        "link": item.get("link", ""),
                        "delivery": item.get("delivery", "")
                    })
            
            if not filtered_items:
                result = {
                    "status": "no_supported_platforms",
                    "product": product,
                    "message": f"No results found on supported platforms for '{product}'"
                }
                return [TextContent(type="text", text=json.dumps(result))]
            
            # Sort by price
            def get_price_num(price_str):
                try:
                    cleaned = re.sub(r'[^\d.]', '', str(price_str or ""))
                    return float(cleaned) if cleaned else float('inf')
                except:
                    return float('inf')
            
            filtered_items.sort(key=lambda x: get_price_num(x["price"]))
            
            # Calculate price stats
            prices = [get_price_num(item["price"]) for item in filtered_items]
            valid_prices = [p for p in prices if p != float('inf')]
            
            price_stats = {}
            if valid_prices:
                price_stats = {
                    "lowest": min(valid_prices),
                    "highest": max(valid_prices),
                    "average": sum(valid_prices) / len(valid_prices),
                    "savings": max(valid_prices) - min(valid_prices)
                }
            
            result = {
                "status": "success",
                "product": product,
                "total_results": len(filtered_items),
                "results": filtered_items[:8],  # Top 8 results
                "price_stats": price_stats,
                "search_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            
            return [TextContent(type="text", text=json.dumps(result))]
            
    except McpError:
        raise
    except Exception as e:
        raise McpError(ErrorData(code=INTERNAL_ERROR, message=str(e)))

# --- Run MCP Server ---
async def main():
    print("🚀 Starting Price Comparison MCP server on http://0.0.0.0:8087")
    await mcp.run_async("streamable-http", host="0.0.0.0", port=8087)

if __name__ == "__main__":
    asyncio.run(main())