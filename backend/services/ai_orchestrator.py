import os
import replicate
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class AIOrchestrator:
    def __init__(self):
        token = os.getenv("REPLICATE_API_TOKEN")
        self.replicate_client = replicate.Client(api_token=token) if token else None

    async def route_request(self, category: str, user_photo_url: str, product_image_url: str) -> Dict[str, Any]:
        """
        Routes the try-on request to the appropriate model based on category.
        """
        if category in ["tops", "dresses", "bottoms", "clothing"]:
            return await self.run_idm_vton(user_photo_url, product_image_url, category)
        elif category in ["jewelry", "accessories"]:
            return await self.run_jewelry_inpainting(user_photo_url, product_image_url)
        else:
            # Fallback to a general purpose model or a smart guess
            return await self.run_general_tryon(user_photo_url, product_image_url)

    async def run_idm_vton(self, person_img_path: str, garment_img_path: str, category: str) -> Dict[str, Any]:
        """
        Runs the TexelModa VTO model via RapidAPI for higher quality.
        """
        logger.info(f"Running TexelModa VTO via RapidAPI for category: {category}")
        try:
            import requests
            
            url = "https://try-on-diffusion.p.rapidapi.com/try-on-file"
            
            headers = {
                "x-rapidapi-key": os.getenv("RAPIDAPI_KEY"),
                "x-rapidapi-host": os.getenv("RAPIDAPI_HOST")
            }
            
            # TexelModa RapidAPI expects files: 'clothing_image' and 'avatar_image'
            with open(garment_img_path, 'rb') as g_file, open(person_img_path, 'rb') as p_file:
                files = {
                    "clothing_image": (os.path.basename(garment_img_path), g_file, "image/png"),
                    "avatar_image": (os.path.basename(person_img_path), p_file, "image/jpeg")
                }
                
                # Optional: Add a prompt based on category
                payload = {
                    "clothing_prompt": f"a {category} item"
                }
                
                logger.info(f"Sending request to TexelModa RapidAPI...")
                response = requests.post(url, data=payload, files=files, headers=headers)
            
            if response.status_code == 200:
                content_type = response.headers.get("Content-Type", "").lower()
                
                # If the response is binary image data
                if "image/" in content_type or response.content.startswith(b"\xff\xd8"):
                    logger.info("RapidAPI returned binary image data. Saving to temp file...")
                    import tempfile
                    # Use a persistent temp file prefix that we can track or just let it be handled by the main cleanup
                    temp_result = tempfile.NamedTemporaryFile(delete=False, suffix=".jpg")
                    temp_result.write(response.content)
                    temp_result.close()
                    return {"status": "success", "result_url": temp_result.name}
                
                try:
                    result_data = response.json()
                    logger.info(f"RapidAPI Raw Response: {result_data}")
                    
                    result_url = result_data.get("output") or result_data.get("url") or result_data.get("image_url")
                    
                    if not result_url:
                        return {"status": "error", "message": "API succeeded but no image URL returned."}
                    
                    return {"status": "success", "result_url": result_url}
                except Exception as json_err:
                    logger.error(f"Failed to parse RapidAPI JSON: {str(json_err)}")
                    # Fallback check for binary data if Content-Type was missing
                    if len(response.content) > 1000: # Heuristic for image data
                        logger.info("Response looks like binary data. Saving anyway...")
                        import tempfile
                        temp_result = tempfile.NamedTemporaryFile(delete=False, suffix=".jpg")
                        temp_result.write(response.content)
                        temp_result.close()
                        return {"status": "success", "result_url": temp_result.name}
                        
                    logger.error(f"Raw response text (first 100): {response.text[:100]}")
                    return {"status": "error", "message": "Invalid response format from API."}
            else:
                logger.error(f"RapidAPI Error: {response.status_code} - {response.text[:500]}")
                return {"status": "error", "message": f"RapidAPI Error: {response.status_code}"}
                
        except Exception as e:
            logger.error(f"Error in TexelModa VTO: {str(e)}")
            return {"status": "error", "message": f"TexelModa API Error: {str(e)}"}

    async def run_jewelry_inpainting(self, person_img: str, accessory_img: str) -> Dict[str, Any]:
        logger.info("Running Jewelry Inpainting pipeline")
        # Logic for SDXL + ControlNet will go here
        return {"status": "success", "result_url": "tmp_jewelry_url"}

    async def run_general_tryon(self, person_img: str, product_img: str) -> Dict[str, Any]:
        logger.info("Running general try-on")
        return {"status": "success", "result_url": "tmp_general_url"}
