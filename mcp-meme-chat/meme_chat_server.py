

import asyncio
import base64
import io
import json
import logging
from typing import Any, Dict, List, Optional, Union
from urllib.parse import urljoin

import httpx
from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.server.stdio import stdio_server
from mcp.types import (
    Resource,
    Tool,
    TextContent,
    ImageContent,
    EmbeddedResource,
)
from PIL import Image, ImageDraw, ImageFont
import requests

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("meme-chat")

class MemeGenerator:
    """Core meme generation functionality"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        self.meme_templates = {
            "drake": "Drake pointing meme template",
            "distracted_boyfriend": "Distracted boyfriend meme template", 
            "woman_yelling_cat": "Woman yelling at cat meme template",
            "two_buttons": "Two buttons choice meme template",
            "expanding_brain": "Expanding brain meme template",
            "this_is_fine": "This is fine dog meme template"
        }
    
    async def generate_meme_from_screenshot(self, image_data: bytes, prompt: str = "") -> Dict[str, Any]:
        """Convert screenshot to meme using AI image generation"""
        try:
            # Analyze the screenshot content first
            analysis = await self._analyze_image(image_data)
            
            # Generate meme prompt based on analysis
            meme_prompt = self._create_meme_prompt(analysis, prompt)
            
            # Generate the meme image
            meme_image = await self._generate_image(meme_prompt)
            
            return {
                "success": True,
                "meme_image": meme_image,
                "analysis": analysis,
                "prompt_used": meme_prompt
            }
        except Exception as e:
            logger.error(f"Error generating meme from screenshot: {e}")
            return {"success": False, "error": str(e)}
    
    async def generate_meme_from_text(self, text_idea: str, template: Optional[str] = None) -> Dict[str, Any]:
        """Generate meme from text description"""
        try:
            # Select appropriate template if not specified
            if not template:
                template = self._select_template_for_text(text_idea)
            
            # Create meme prompt
            meme_prompt = f"Create a {template} meme with the text: {text_idea}. Make it funny and relatable."
            
            # Generate the meme
            meme_image = await self._generate_image(meme_prompt)
            
            return {
                "success": True,
                "meme_image": meme_image,
                "template_used": template,
                "prompt_used": meme_prompt
            }
        except Exception as e:
            logger.error(f"Error generating meme from text: {e}")
            return {"success": False, "error": str(e)}
    
    async def add_caption_to_image(self, image_data: bytes, caption: str = "", auto_generate: bool = False) -> Dict[str, Any]:
        """Add caption to existing image or auto-generate one"""
        try:
            if auto_generate:
                # Analyze image and generate funny caption
                analysis = await self._analyze_image(image_data)
                caption = await self._generate_funny_caption(analysis)
            
            # Add caption to image
            captioned_image = await self._add_text_to_image(image_data, caption)
            
            return {
                "success": True,
                "captioned_image": captioned_image,
                "caption_used": caption
            }
        except Exception as e:
            logger.error(f"Error adding caption to image: {e}")
            return {"success": False, "error": str(e)}
    
    async def _analyze_image(self, image_data: bytes) -> str:
        """Analyze image content for meme generation"""
        # This would integrate with vision AI to understand the image
        # For now, return a placeholder
        return "Image analysis: Contains text conversation or screenshot content"
    
    def _create_meme_prompt(self, analysis: str, user_prompt: str = "") -> str:
        """Create AI prompt for meme generation"""
        base_prompt = f"Create a funny meme based on this image analysis: {analysis}"
        if user_prompt:
            base_prompt += f" User wants: {user_prompt}"
        base_prompt += " Make it humorous and shareable."
        return base_prompt
    
    def _select_template_for_text(self, text: str) -> str:
        """Select appropriate meme template based on text content"""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ["choice", "decide", "or"]):
            return "two_buttons"
        elif any(word in text_lower for word in ["smart", "brain", "think"]):
            return "expanding_brain"
        elif any(word in text_lower for word in ["fine", "okay", "problem"]):
            return "this_is_fine"
        else:
            return "drake"  # Default template
    
    async def _generate_image(self, prompt: str) -> str:
        """Generate image using AI service (placeholder for actual implementation)"""
        # This would integrate with your preferred AI image generation service
        # Return base64 encoded image data
        return "base64_encoded_meme_image_data_here"
    
    async def _generate_funny_caption(self, analysis: str) -> str:
        """Generate funny caption based on image analysis"""
        # This would use AI to generate witty captions
        return "When you realize it's Monday again"
    
    async def _add_text_to_image(self, image_data: bytes, text: str) -> str:
        """Add text overlay to image"""
        try:
            # Load image
            image = Image.open(io.BytesIO(image_data))
            draw = ImageDraw.Draw(image)
            
            # Add text (simplified implementation)
            width, height = image.size
            # This would be more sophisticated with proper font sizing and positioning
            draw.text((width//2, height-50), text, fill="white", anchor="mm")
            
            # Convert back to base64
            buffer = io.BytesIO()
            image.save(buffer, format="PNG")
            return base64.b64encode(buffer.getvalue()).decode()
        except Exception as e:
            logger.error(f"Error adding text to image: {e}")
            raise

# Initialize the MCP server
server = Server("meme-chat")
meme_gen = MemeGenerator()

@server.list_tools()
async def handle_list_tools() -> List[Tool]:
    """List available meme generation tools"""
    return [
        Tool(
            name="screenshot_to_meme",
            description="Convert a screenshot into a meme",
            inputSchema={
                "type": "object",
                "properties": {
                    "image_data": {
                        "type": "string",
                        "description": "Base64 encoded image data of the screenshot"
                    },
                    "prompt": {
                        "type": "string", 
                        "description": "Optional prompt for meme style/content"
                    }
                },
                "required": ["image_data"]
            }
        ),
        Tool(
            name="text_to_meme",
            description="Generate a meme from text description",
            inputSchema={
                "type": "object",
                "properties": {
                    "text_idea": {
                        "type": "string",
                        "description": "Text description of the meme idea"
                    },
                    "template": {
                        "type": "string",
                        "description": "Optional meme template to use",
                        "enum": list(meme_gen.meme_templates.keys())
                    }
                },
                "required": ["text_idea"]
            }
        ),
        Tool(
            name="add_caption",
            description="Add caption to an image or auto-generate one",
            inputSchema={
                "type": "object", 
                "properties": {
                    "image_data": {
                        "type": "string",
                        "description": "Base64 encoded image data"
                    },
                    "caption": {
                        "type": "string",
                        "description": "Caption text to add"
                    },
                    "auto_generate": {
                        "type": "boolean",
                        "description": "Whether to auto-generate a funny caption",
                        "default": False
                    }
                },
                "required": ["image_data"]
            }
        ),
        Tool(
            name="list_templates",
            description="List available meme templates",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        )
    ]

@server.call_tool()
async def handle_call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
    """Handle tool calls for meme generation"""
    
    if name == "screenshot_to_meme":
        image_data = base64.b64decode(arguments["image_data"])
        prompt = arguments.get("prompt", "")
        
        result = await meme_gen.generate_meme_from_screenshot(image_data, prompt)
        return [TextContent(type="text", text=json.dumps(result, indent=2))]
    
    elif name == "text_to_meme":
        text_idea = arguments["text_idea"]
        template = arguments.get("template")
        
        result = await meme_gen.generate_meme_from_text(text_idea, template)
        return [TextContent(type="text", text=json.dumps(result, indent=2))]
    
    elif name == "add_caption":
        image_data = base64.b64decode(arguments["image_data"])
        caption = arguments.get("caption", "")
        auto_generate = arguments.get("auto_generate", False)
        
        result = await meme_gen.add_caption_to_image(image_data, caption, auto_generate)
        return [TextContent(type="text", text=json.dumps(result, indent=2))]
    
    elif name == "list_templates":
        templates = {
            "available_templates": meme_gen.meme_templates,
            "usage": "Use template names as the 'template' parameter in text_to_meme"
        }
        return [TextContent(type="text", text=json.dumps(templates, indent=2))]
    
    else:
        raise ValueError(f"Unknown tool: {name}")

async def main():
    """Run the MemeAChat MCP server"""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="meme-chat",
                server_version="1.0.0",
                capabilities=server.get_capabilities(
                    notification_options=None,
                    experimental_capabilities=None,
                ),
            ),
        )

if __name__ == "__main__":
    asyncio.run(main())