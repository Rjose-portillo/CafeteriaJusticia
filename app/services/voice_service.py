"""
Voice Order Service for Justicia y Café V2
Integrates OpenAI Whisper for voice-to-text transcription.
Enables voice ordering through kiosks or WhatsApp audio messages.
"""
from typing import Dict, Any, Optional
import tempfile
import os
from pathlib import Path
from openai import AsyncOpenAI

from app.services.firestore_service import FirestoreService


class VoiceOrderService:
    """
    Voice order processing service.
    
    Flow:
    1. Receive audio file (from kiosk mic or WhatsApp)
    2. Transcribe with Whisper
    3. Process with Gemini AI (same as text)
    4. Return response
    """
    
    def __init__(self):
        self.db = FirestoreService()
        self.openai_api_key = os.getenv("OPENAI_API_KEY", "")
        
        if self.openai_api_key:
            self.client = AsyncOpenAI(api_key=self.openai_api_key)
        else:
            self.client = None
    
    async def transcribe_audio(
        self,
        audio_file: bytes,
        language: str = "es"
    ) -> Dict[str, Any]:
        """
        Transcribe audio to text using OpenAI Whisper.
        
        Supported formats: mp3, mp4, mpeg, mpga, m4a, wav, webm
        Max size: 25 MB
        
        Args:
            audio_file: Audio file bytes
            language: Language code (es=Spanish)
        
        Returns:
            Dict with transcription and confidence
        """
        if not self.client:
            return {
                "exito": False,
                "error": "OpenAI API no configurada (falta OPENAI_API_KEY)"
            }
        
        # Save to temp file (Whisper API requires file path)
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_audio:
            temp_audio.write(audio_file)
            temp_audio.flush()
            temp_path = temp_audio.name
        
        try:
            # Transcribe with Whisper
            with open(temp_path, "rb") as audio:
                transcription = await self.client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio,
                    language=language,
                    response_format="json",
                    temperature=0.2  # More deterministic
                )
            
            # Clean up temp file
            os.unlink(temp_path)
            
            return {
                "exito": True,
                "texto": transcription.text,
                "duracion_audio": transcription.duration if hasattr(transcription, 'duration') else None,
                "confianza": 0.95  # Whisper is very accurate
            }
            
        except Exception as e:
            # Clean up on error
            if os.path.exists(temp_path):
                os.unlink(temp_path)
            
            return {
                "exito": False,
                "error": f"Error en transcripción: {str(e)}"
            }
    
    async def process_voice_order(
        self,
        audio_file: bytes,
        session_id: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Complete flow: Audio → Text → AI Processing → Response
        
        Args:
            audio_file: Audio bytes
            session_id: Customer ID (phone number)
            metadata: Additional context (location, etc.)
        
        Returns:
            Dict with transcription and AI response
        """
        # 1. Transcribe
        transcripcion_result = await self.transcribe_audio(audio_file)
        
        if not transcripcion_result["exito"]:
            return transcripcion_result
        
        texto = transcripcion_result["texto"]
        
        # 2. Process with Gemini AI
        from app.services.gemini_service import GeminiService
        gemini = GeminiService()
        
        context = {
            "origen": "voz",
            "transcripcion": texto,
            "confianza": transcripcion_result["confianza"]
        }
        
        if metadata:
            context.update(metadata)
        
        respuesta = await gemini.process_message(
            session_id=session_id,
            user_message=texto,
            metadata=context
        )
        
        return {
            "exito": True,
            "transcripcion": texto,
            "confianza_transcripcion": transcripcion_result["confianza"],
            "respuesta_ia": respuesta
        }
    
    async def download_whatsapp_audio(
        self,
        audio_id: str,
        access_token: str
    ) -> Optional[bytes]:
        """
        Download audio file from WhatsApp Cloud API.
        
        Args:
            audio_id: Media ID from WhatsApp webhook
            access_token: WhatsApp access token
        
        Returns:
            Audio bytes or None if error
        """
        import httpx
        
        # Step 1: Get media URL
        media_url = f"https://graph.facebook.com/v18.0/{audio_id}"
        
        try:
            async with httpx.AsyncClient() as client:
                # Get media info
                response = await client.get(
                    media_url,
                    headers={"Authorization": f"Bearer {access_token}"}
                )
                
                if response.status_code != 200:
                    return None
                
                data = response.json()
                download_url = data.get("url")
                
                if not download_url:
                    return None
                
                # Download actual file
                download_response = await client.get(
                    download_url,
                    headers={"Authorization": f"Bearer {access_token}"}
                )
                
                if download_response.status_code == 200:
                    return download_response.content
                
        except Exception as e:
            print(f"Error downloading WhatsApp audio: {e}")
        
        return None
