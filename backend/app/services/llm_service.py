"""
LLM service for language model interactions.

Supports both local Ollama models and OpenAI API
with streaming and non-streaming responses.
"""

from typing import Any, AsyncGenerator, Dict, List, Optional

import httpx

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class LLMService:
    """
    Service for interacting with language models.
    
    Supports:
    - OpenRouter models via API
    - Local Ollama models
    - Streaming responses
    - Conversation history
    """

    def __init__(
        self,
        use_local: Optional[bool] = None,
        model_name: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> None:
        """
        Initialize the LLM service.
        
        Args:
            use_local: Whether to use local Ollama instead of OpenAI
            model_name: Model name to use
            temperature: Generation temperature
            max_tokens: Maximum tokens in response
        """
        self.use_local = use_local if use_local is not None else settings.USE_LOCAL_LLM
        self.temperature = temperature or settings.LLM_TEMPERATURE
        self.max_tokens = max_tokens or settings.LLM_MAX_TOKENS
        
        if self.use_local:
            self.model_name = model_name or settings.OLLAMA_MODEL
            self.base_url = settings.OLLAMA_BASE_URL
            logger.info(f"Using local Ollama model: {self.model_name}")
        else:
            self.model_name = model_name or settings.OPENROUTER_MODEL
            if not settings.OPENROUTER_API_KEY:
                logger.warning("OpenRouter API key not set!")
            self.base_url = "https://openrouter.ai/api/v1"
            self.api_key = settings.OPENROUTER_API_KEY
            logger.info(f"Using OpenRouter model: {self.model_name}")

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """
        Generate a response from the LLM.
        
        Args:
            prompt: User prompt
            system_prompt: System prompt for context
            history: Conversation history
            temperature: Override temperature
            max_tokens: Override max tokens
            
        Returns:
            str: Generated response
        """
        if self.use_local:
            return await self._generate_ollama(
                prompt, system_prompt, history, temperature, max_tokens
            )
        else:
            return await self._generate_openrouter(
                prompt, system_prompt, history, temperature, max_tokens
            )

    async def generate_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> AsyncGenerator[str, None]:
        """
        Generate a streaming response from the LLM.
        
        Args:
            prompt: User prompt
            system_prompt: System prompt for context
            history: Conversation history
            temperature: Override temperature
            max_tokens: Override max tokens
            
        Yields:
            str: Generated tokens
        """
        if self.use_local:
            async for token in self._stream_ollama(
                prompt, system_prompt, history, temperature, max_tokens
            ):
                yield token
        else:
            async for token in self._stream_openrouter(
                prompt, system_prompt, history, temperature, max_tokens
            ):
                yield token

    async def _generate_openrouter(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """Generate response using OpenRouter API."""
        messages = self._build_messages(prompt, system_prompt, history)
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.model_name,
                        "messages": messages,
                        "temperature": temperature or self.temperature,
                        "max_tokens": max_tokens or self.max_tokens,
                    },
                    timeout=120.0,
                )
                response.raise_for_status()
                
                data = response.json()
                return data["choices"][0]["message"]["content"] or ""
                
        except Exception as e:
            logger.error(f"OpenRouter API error: {e}")
            raise

    async def _stream_openrouter(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> AsyncGenerator[str, None]:
        """Stream response using OpenRouter API."""
        messages = self._build_messages(prompt, system_prompt, history)
        
        try:
            async with httpx.AsyncClient() as client:
                async with client.stream(
                    "POST",
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.model_name,
                        "messages": messages,
                        "temperature": temperature or self.temperature,
                        "max_tokens": max_tokens or self.max_tokens,
                        "stream": True,
                    },
                    timeout=120.0,
                ) as response:
                    response.raise_for_status()
                    
                    import json
                    async for line in response.aiter_lines():
                        if line:
                            try:
                                # Remove "data: " prefix for SSE
                                if line.startswith("data: "):
                                    line = line[6:]
                                
                                # Skip [DONE] message
                                if line == "[DONE]":
                                    break
                                    
                                data = json.loads(line)
                                content = data["choices"][0]["delta"].get("content", "")
                                if content:
                                    yield content
                            except (json.JSONDecodeError, KeyError, IndexError):
                                continue
                                
        except Exception as e:
            logger.error(f"OpenRouter streaming error: {e}")
            raise

    async def _generate_ollama(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """Generate response using Ollama API."""
        messages = self._build_messages(prompt, system_prompt, history)
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/api/chat",
                    json={
                        "model": self.model_name,
                        "messages": messages,
                        "stream": False,
                        "options": {
                            "temperature": temperature or self.temperature,
                            "num_predict": max_tokens or self.max_tokens,
                        },
                    },
                    timeout=120.0,
                )
                response.raise_for_status()
                
                data = response.json()
                return data.get("message", {}).get("content", "")
                
        except httpx.HTTPError as e:
            logger.error(f"Ollama API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error calling Ollama: {e}")
            raise

    async def _stream_ollama(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> AsyncGenerator[str, None]:
        """Stream response using Ollama API."""
        messages = self._build_messages(prompt, system_prompt, history)
        
        try:
            async with httpx.AsyncClient() as client:
                async with client.stream(
                    "POST",
                    f"{self.base_url}/api/chat",
                    json={
                        "model": self.model_name,
                        "messages": messages,
                        "stream": True,
                        "options": {
                            "temperature": temperature or self.temperature,
                            "num_predict": max_tokens or self.max_tokens,
                        },
                    },
                    timeout=120.0,
                ) as response:
                    response.raise_for_status()
                    
                    import json
                    async for line in response.aiter_lines():
                        if line:
                            try:
                                data = json.loads(line)
                                content = data.get("message", {}).get("content", "")
                                if content:
                                    yield content
                            except json.JSONDecodeError:
                                continue
                                
        except httpx.HTTPError as e:
            logger.error(f"Ollama streaming error: {e}")
            raise

    def _build_messages(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> List[Dict[str, str]]:
        """Build message list for chat completion."""
        messages = []
        
        # Add system prompt
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        # Add history
        if history:
            messages.extend(history)
        
        # Add current prompt
        messages.append({"role": "user", "content": prompt})
        
        return messages

    async def check_health(self) -> Dict[str, Any]:
        """
        Check if the LLM service is healthy.
        
        Returns:
            dict: Health status
        """
        try:
            if self.use_local:
                async with httpx.AsyncClient() as client:
                    response = await client.get(
                        f"{self.base_url}/api/tags",
                        timeout=10.0,
                    )
                    response.raise_for_status()
                    return {"status": "healthy", "provider": "ollama", "model": self.model_name}
            else:
                # Simple check for OpenRouter
                async with httpx.AsyncClient() as client:
                    response = await client.get(
                        f"{self.base_url}/models",
                        headers={"Authorization": f"Bearer {self.api_key}"},
                        timeout=10.0,
                    )
                    response.raise_for_status()
                    return {"status": "healthy", "provider": "openrouter", "model": self.model_name}
        except Exception as e:
            return {"status": "unhealthy", "error": str(e)}


# Singleton instance
_llm_service: Optional[LLMService] = None


def get_llm_service() -> LLMService:
    """
    Get the global LLM service instance.
    
    Returns:
        LLMService: Singleton LLM service
    """
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
