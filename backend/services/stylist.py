import os
from openai import OpenAI
import logging

logger = logging.getLogger(__name__)

class AIStylistService:
    def __init__(self):
        # We can use OpenRouter or direct OpenAI depending on the .env
        self.api_key = os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY")
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1" if os.getenv("OPENROUTER_API_KEY") else None,
            api_key=self.api_key
        )

    async def get_styling_advice(self, product_title: str, category: str) -> str:
        """
        Provides fashion advice based on the product.
        """
        logger.info(f"Getting styling advice for: {product_title}")
        try:
            response = self.client.chat.completions.create(
                model=os.getenv("OPENROUTER_MODEL", "google/gemini-2.0-flash-exp:free"),
                messages=[
                    {"role": "system", "content": "You are a professional world-class fashion stylist. Provide concise, high-end fashion advice for a user who just tried on a specific product virtually."},
                    {"role": "user", "content": f"I just tried on this {category}: {product_title}. Give me some advice on how to style it and what other items would go well with it."}
                ],
                max_tokens=200
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Error in AI Stylist: {str(e)}")
            return "That looks great on you! Try pairing it with neutral tones for a sophisticated look."

    async def get_copilot_analysis(self, user_photo_path: str, product_image_path: str) -> str:
        """
        Uses Vision LLM to analyze the match between the user and the garment.
        """
        logger.info("[COPILOT] Running vision analysis...")
        try:
            import base64
            
            def encode_image(image_path):
                with open(image_path, "rb") as image_file:
                    return base64.b64encode(image_file.read()).decode('utf-8')

            user_b64 = encode_image(user_photo_path)
            prod_b64 = encode_image(product_image_path)
            
            model = os.getenv("OPENROUTER_MODEL_VISION", "google/gemini-2.0-flash-exp:free")
            
            response = self.client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "Analyze the visual harmony between this person and this garment. Provide a 'Style Match Score' out of 100 and brief professional comments on fit, color complementarity, and overall vibe. Keep it concise but premium."},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{user_b64}"}},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{prod_b64}"}}
                        ]
                    }
                ],
                max_tokens=300
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Error in Wardrobe Copilot: {str(e)}")
            return "Unable to perform visual analysis at this time. However, the silhouette match looks promising!"
