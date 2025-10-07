import os
import logging
import requests
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

class LLMService:
    def __init__(self):
        # Read API keys from environment variables
        groq_key = os.getenv("GROQ_API_KEY")
        self.hf_token = os.getenv("HF_API_TOKEN")
        self.groq_api_key = groq_key or ""
        self.groq_api_url = "https://api.groq.com/openai/v1/chat/completions"

        
    def summarize_verse(self, verse_text: str, reference: str) -> str:
        """Generate a summary for a single Bible verse"""
        try:
            prompt = f"""
            Please provide a clear, concise summary of this Bible verse:
            
            Reference: {reference}
            Text: {verse_text}
            
            Provide:
            1. Main theme/message
            2. Key context
            3. Practical application
            
            Keep it under 100 words.
            """
            
            # Use faster, more reliable model
            response = self.groq_client.chat.completions.create(
                model="llama-3.1-8b-instant",  # Faster than mixtral
                messages=[{"role": "user", "content": prompt}],
                max_tokens=200,
                temperature=0.3
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Verse summary error: {e}")
            return "Summary unavailable"
    
    def synthesize_comprehensive_answer(
        self, 
        query: str, 
        bible_verses: List[Dict], 
        web_results: Dict
    ) -> str:
        """Create a comprehensive answer combining Bible and web sources."""
        # Prepare Bible context
        bible_context = (
    "BIBLICAL EVIDENCE:\n" +
    "\n".join(f"• {v['reference']}: {v['text'][:200]}..." for v in bible_verses[:10])
    if bible_verses else
    "BIBLICAL EVIDENCE:\n• No direct Bible verses found on this topic.\n"
)
        
        # Prepare web context
        web_context = "WEB RESEARCH:\n"
        for source in ("google", "reddit", "youtube"):
            entries = web_results.get(f"{source}_results", []) or web_results.get(source, [])
            if entries:
                web_context += f"\n{source.upper()} SOURCES:\n"
                for entry in entries[:3]:
                    title = entry.get('title', '')
                    url = entry.get('url', '')
                    snippet = entry.get('snippet', '')[:150]
                    web_context += f"• {title}: {snippet}... ({url})\n"

        prompt = f"""
        Question: {query}
        
        {bible_context}
        
        {web_context}
        
        Please provide a comprehensive answer that:
        1. Directly addresses the question "{query}"
        2. Synthesizes information from Bible verses and web sources
        3. Provides a balanced, well-reasoned conclusion
        4. Cites specific Bible references
        5. Mentions key points from web sources
        6. Uses clear, engaging language
        
        Structure your response with:
        - Introduction addressing the question
        - Biblical perspective with verse citations
        - Additional insights from research
        - Final conclusion
        
        Aim for 300-500 words.
        """

        # Collect answers in priority order - using faster, more reliable models
        answers: List[Dict[str, str]] = []

        # 1) Groq (llama-3.1-8b-instant) - FAST and free-friendly
        if self.groq_api_key:
            try:
                headers = {
                    "Authorization": f"Bearer {self.groq_api_key}",
                    "Content-Type": "application/json",
                }
                payload = {
                    "model": "llama-3.1-8b-instant",
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 600,
                    "temperature": 0.3,
                }
                r = requests.post(self.groq_api_url, headers=headers, json=payload, timeout=30)
                r.raise_for_status()
                data = r.json()
                text = data.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
                if text:
                    answers.append({"provider": "groq", "model": "llama-3.1-8b-instant", "text": text})
            except Exception as e:
                logger.error(f"Groq synthesis failed: {e}")
                # Try secondary model
                try:
                    headers = {
                        "Authorization": f"Bearer {self.groq_api_key}",
                        "Content-Type": "application/json",
                    }
                    payload = {
                        "model": "gemma2-9b-it",
                        "messages": [{"role": "user", "content": prompt}],
                        "max_tokens": 600,
                        "temperature": 0.3,
                    }
                    r = requests.post(self.groq_api_url, headers=headers, json=payload, timeout=30)
                    r.raise_for_status()
                    data = r.json()
                    text = data.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
                    if text:
                        answers.append({"provider": "groq", "model": "gemma2-9b-it", "text": text})
                except Exception as e2:
                    logger.error(f"Secondary Groq model failed: {e2}")

        # 2) Hugging Face - Optional lightweight fallback
        if self.hf_token:
            try:
                hf_headers = {"Authorization": f"Bearer {self.hf_token}"}
                hf_payload = {
                    "inputs": prompt,
                    "parameters": {"max_new_tokens": 600, "temperature": 0.3}
                }
                # Keep a generally accessible model to avoid gating
                hf_url = "https://api-inference.huggingface.co/models/mistralai/Mistral-7B-Instruct-v0.2"
                hf_resp = requests.post(hf_url, headers=hf_headers, json=hf_payload, timeout=30)  # Reduced timeout
                hf_resp.raise_for_status()
                data = hf_resp.json()
                # Responses can be a list of dicts with 'generated_text'
                if isinstance(data, list) and data and isinstance(data[0], dict) and 'generated_text' in data[0]:
                    text = data[0]['generated_text']
                elif isinstance(data, dict) and 'generated_text' in data:
                    text = data['generated_text']
                else:
                    # Some models return [{"summary_text": ...}] or other keys; fallback best-effort
                    text = str(data)
                answers.append({"provider": "huggingface", "model": "mistralai/Mistral-7B-Instruct-v0.2", "text": text.strip()})
            except Exception as e:
                logger.error(f"Hugging Face synthesis failed: {e}")

        if not answers:
            # Fallback: Generate a basic response without external APIs
            return self._generate_fallback_answer(query, bible_verses, web_results)

        # If multiple answers, compose a brief combined conclusion
        if len(answers) == 1:
            return answers[0]["text"]

        primary = answers[0]["text"]
        extras = []
        for ans in answers[1:]:
            extras.append(f"From {ans['provider']} ({ans['model']}): {ans['text'][:400]}")
        combined = primary + "\n\nAdditional perspectives:\n" + "\n\n".join(extras)
        return combined

    def _generate_fallback_answer(self, query: str, bible_verses: List[Dict], web_results: Dict) -> str:
        """Generate a basic answer without external AI APIs"""
        # Prepare Bible context
        bible_context = ""
        if bible_verses:
            bible_context = "BIBLICAL EVIDENCE:\n"
            for v in bible_verses[:5]:
                ref = v.get('reference', f"{v.get('book_name', '')} {v.get('chapter', '')}:{v.get('verse_number', '')}")
                text = v.get('text', '')[:200]
                bible_context += f"• {ref}: {text}...\n"
        else:
            bible_context = "BIBLICAL EVIDENCE:\n• No direct Bible verses found on this topic.\n"

        # Prepare web context
        web_context = "WEB RESEARCH:\n"
        for source in ("google", "reddit", "youtube"):
            entries = web_results.get(f"{source}_results", []) or web_results.get(source, [])
            if entries:
                web_context += f"\n{source.upper()} SOURCES:\n"
                for entry in entries[:2]:  # Limit to 2 per source
                    title = entry.get('title', '')
                    url = entry.get('url', '')
                    snippet = entry.get('snippet', '')[:100]
                    web_context += f"• {title}: {snippet}... ({url})\n"

        # Generate a structured response
        response = f"""Based on the available information about "{query}":

{bible_context}

{web_context}

SUMMARY:
This is a complex theological question that requires careful consideration of both biblical texts and historical context. The Bible provides foundational principles, while additional research can offer contemporary perspectives and scholarly insights.

For a more detailed analysis, consider consulting with biblical scholars or theological resources that can provide deeper context and interpretation of the relevant passages."""
        
        return response
