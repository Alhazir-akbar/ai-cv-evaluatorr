"""
LLM client with multi-provider support (Replicate + OpenRouter).
"""
import os
import json
import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime
import replicate
import httpx

from app.core.config import settings


class LLMClient:
    """
    Multi-provider LLM client with automatic fallback.
    Supports Replicate (primary) and OpenRouter (backup).
    """
    
    def __init__(self):
        self.providers = settings.llm_providers
        self.timeout = settings.LLM_TIMEOUT
        self.max_retries = settings.LLM_MAX_RETRIES
        
    async def complete(
        self,
        prompt: str,
        temperature: float = None,
        max_tokens: int = None,
        system_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate completion with automatic provider fallback.
        
        Args:
            prompt: User prompt
            temperature: Sampling temperature (0-1)
            max_tokens: Maximum tokens to generate
            system_prompt: Optional system prompt
            
        Returns:
            Dict containing:
                - content: Generated text
                - provider: Provider used
                - tokens_used: Token count
                - cost: Estimated cost in USD
                - latency_ms: Response time
        """
        temperature = temperature or settings.LLM_TEMPERATURE
        max_tokens = max_tokens or settings.LLM_MAX_TOKENS
        
        last_error = None
        
        for provider in self.providers:
            try:
                print(f"🔄 Trying {provider}...")
                
                start_time = datetime.now()
                
                if provider == "replicate":
                    result = await self._call_replicate(prompt, temperature, max_tokens, system_prompt)
                elif provider == "openrouter":
                    result = await self._call_openrouter(prompt, temperature, max_tokens, system_prompt)
                else:
                    print(f"  Unknown provider: {provider}")
                    continue
                
                # Calculate latency
                latency_ms = (datetime.now() - start_time).total_seconds() * 1000
                result["latency_ms"] = latency_ms
                result["provider"] = provider
                
                print(f" Success with {provider}! ({latency_ms:.0f}ms)")
                return result
                
            except Exception as e:
                last_error = e
                print(f"❌ {provider} failed: {str(e)}")
                print(f"🔄 Falling back to next provider...")
                continue
        
        # All providers failed
        raise Exception(f"All LLM providers failed. Last error: {str(last_error)}")
    
    async def _call_replicate(
        self,
        prompt: str,
        temperature: float,
        max_tokens: int,
        system_prompt: Optional[str]
    ) -> Dict[str, Any]:
        """Call Replicate API."""
        # Build input
        input_data = {
            "prompt": prompt,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "top_p": 0.9,
        }
        
        if system_prompt:
            input_data["system_prompt"] = system_prompt
        
        # Run model
        output = await asyncio.to_thread(
            replicate.run,
            settings.REPLICATE_MODEL,
            input=input_data
        )
        
        # Combine output chunks
        content = "".join(output) if isinstance(output, list) else str(output)
        
        # Estimate tokens (rough approximation: 1 token ≈ 4 characters)
        tokens_in = len(prompt) // 4
        tokens_out = len(content) // 4
        total_tokens = tokens_in + tokens_out
        
        # Estimate cost (Replicate pricing: $0.65 per 1M input, $2.75 per 1M output)
        cost = (tokens_in / 1_000_000 * 0.65) + (tokens_out / 1_000_000 * 2.75)
        
        return {
            "content": content,
            "tokens_used": total_tokens,
            "tokens_input": tokens_in,
            "tokens_output": tokens_out,
            "cost": cost
        }
    
    async def _call_openrouter(
        self,
        prompt: str,
        temperature: float,
        max_tokens: int,
        system_prompt: Optional[str]
    ) -> Dict[str, Any]:
        """Call OpenRouter API."""
        # Build messages
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        # Make request
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "https://cv-screening.local",
                    "X-Title": "CV Screening System"
                },
                json={
                    "model": settings.OPENROUTER_MODEL,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens
                }
            )
        
        response.raise_for_status()
        result = response.json()
        
        # Extract content
        content = result["choices"][0]["message"]["content"]
        
        # Get token usage
        usage = result.get("usage", {})
        tokens_in = usage.get("prompt_tokens", 0)
        tokens_out = usage.get("completion_tokens", 0)
        total_tokens = usage.get("total_tokens", tokens_in + tokens_out)
        
        # Estimate cost (OpenRouter pricing: $0.52 per 1M input, $0.75 per 1M output)
        cost = (tokens_in / 1_000_000 * 0.52) + (tokens_out / 1_000_000 * 0.75)
        
        return {
            "content": content,
            "tokens_used": total_tokens,
            "tokens_input": tokens_in,
            "tokens_output": tokens_out,
            "cost": cost
        }
    
    async def extract_json(self, response_text: str) -> Dict[str, Any]:
        """
        Extract JSON from LLM response.
        Handles cases where LLM adds explanation text around JSON.
        
        Args:
            response_text: Raw LLM response
            
        Returns:
            Parsed JSON dict
        """
        import re
        
        # Try direct JSON parse first
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            pass
        
        # Try to find JSON in text
        json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass
        
        # Try to find JSON array
        json_match = re.search(r'\[.*\]', response_text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass
        
        raise ValueError(f"No valid JSON found in response: {response_text[:200]}...")


# Global LLM client instance
llm_client = LLMClient()
