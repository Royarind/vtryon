import os
import replicate
import logging
from typing import List

logger = logging.getLogger(__name__)

class SegmentationService:
    def __init__(self):
        # Using local rembg now
        pass

    async def segment_product(self, image_url: str) -> str:
        """
        Uses the local rembg library to remove background for 100% free.
        Returns a base64 string or saves to a local temp file.
        """
        if not image_url:
            return None
            
        logger.info(f"Segmenting image locally: {image_url}")
        try:
            import requests
            from rembg import remove
            from PIL import Image
            import io
            import base64

            # Download the image
            response = requests.get(image_url)
            input_image = Image.open(io.BytesIO(response.content))
            
            # Remove background locally
            output_image = remove(input_image)
            
            # Convert to RGB if necessary for VTO models (many expect 3-channel + mask separately, but transparency works for some)
            # For now, we save it as a transparent PNG and return the data URI or local path
            buffered = io.BytesIO()
            output_image.save(buffered, format="PNG")
            img_str = base64.b64encode(buffered.getvalue()).decode()
            
            # Since many HF spaces expect a file path, we'll save a temp file
            import tempfile
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
            output_image.save(temp_file.name)
            
            return temp_file.name
        except Exception as e:
            logger.error(f"Error in local segmentation: {str(e)}")
            return image_url # Fallback to original
