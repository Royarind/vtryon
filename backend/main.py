import os
import json
import logging
import tempfile
import shutil
from datetime import datetime
from contextlib import asynccontextmanager
from typing import List, Optional

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv

# Import Services
from services.scraper import ScraperService
from services.ai_orchestrator import AIOrchestrator
from services.segmentation import SegmentationService
from services.stylist import AIStylistService
from services.scene_generator import SceneGeneratorService
from services.mesh_generator import MeshGeneratorService
from services.closet_db import ClosetDBService

# Load environment variables
load_dotenv()

# Configure Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize individual services
scraper_service = ScraperService()
orchestrator = AIOrchestrator()
segmenter = SegmentationService()
stylist = AIStylistService()
scene_gen = SceneGeneratorService()
mesh_gen = MeshGeneratorService()
closet_db = ClosetDBService()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize playwright
    logger.info("Starting up: Initializing scraper service...")
    await scraper_service.start()
    yield
    # Shutdown: Clean up
    logger.info("Shutting down: Cleaning up resources...")
    try:
        await scraper_service.stop()
    except Exception as e:
        logger.error(f"Error during shutdown cleanup: {e}")

# Initialize FastAPI App
app = FastAPI(title="OmniTry API", lifespan=lifespan)

# Ensure outputs directory exists
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUTS_DIR = os.path.join(BASE_DIR, "outputs")
os.makedirs(OUTPUTS_DIR, exist_ok=True)

# Mount Static Files
app.mount("/outputs", StaticFiles(directory=OUTPUTS_DIR), name="outputs")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "OmniTry Backend is running"}

@app.get("/api/closet")
async def get_closet():
    return closet_db.get_closet()

@app.post("/api/closet/clear")
async def clear_closet():
    closet_db.clear_closet()
    return {"status": "success"}

class MeshRequest(BaseModel):
    image_filename: str

@app.post("/api/generate-3d")
async def generate_3d(request: MeshRequest):
    """Generates a 3D mesh for a previously generated 2D result."""
    try:
        image_path = os.path.join(OUTPUTS_DIR, request.image_filename)
        if not os.path.exists(image_path):
            raise HTTPException(status_code=404, detail="Image not found")
        
        mesh_local_path = await mesh_gen.generate_3d_mesh(image_path, OUTPUTS_DIR)
        if mesh_local_path:
            mesh_url = f"http://localhost:8000/outputs/{os.path.basename(mesh_local_path)}"
            return {"status": "success", "mesh_url": mesh_url}
        else:
            return {"status": "error", "message": "3D generation failed"}
    except Exception as e:
        logger.error(f"Error in async 3D generation: {str(e)}")
        return {"status": "error", "message": str(e)}

@app.post("/api/try-on")
async def start_try_on(
    user_photo: UploadFile = File(...),
    request_data: str = Form(...)
):
    try:
        # 0. Parse Form Data
        data = json.loads(request_data)
        product_urls = data.get("product_urls", data.get("urls", []))
        category = data.get("category", "clothing")
        scene_type = data.get("scene", None)

        if not product_urls:
            return {"status": "error", "message": "No product URLs provided."}

        # 1. Save the user photo to a temp file
        user_photo_temp = tempfile.NamedTemporaryFile(delete=False, suffix=".jpg")
        try:
            shutil.copyfileobj(user_photo.file, user_photo_temp)
            user_photo_temp.close()
            
            # 2. Extract product data
            product_data = await scraper_service.extract_product_data(product_urls[0])
            if "error" in product_data:
                return {"status": "error", "message": product_data["error"]}
            
            main_image_url = product_data.get("main_image_url")
            if not main_image_url:
                return {"status": "error", "message": "Could not find a product image. Please try another URL."}

            # 5. [Smart Closet Persistence]
            product_data["category"] = category
            closet_db.add_item(product_data)

            # 3. Segment product image
            segmented_path = await segmenter.segment_product(main_image_url)
            
            # 4. Route to AI Model
            logger.info("Routing request to AI Orchestrator...")
            result = await orchestrator.route_request(
                category=category,
                user_photo_url=user_photo_temp.name,
                product_image_url=segmented_path
            )
            
            if result.get("status") == "error":
                return result

            # 5. Move result to static outputs folder
            result_local_path = result.get("result_url")
            image_filename = None
            
            # [LIFESTYLE MOOD FIX] Ensure result is local for blending
            is_remote_result = result_local_path and result_local_path.startswith("http")
            
            # Logic for Lifestyle Scene (Feature 1)
            if scene_type and result_local_path:
                logger.info(f"Generating lifestyle scene: {scene_type}")
                
                # If remote, download to a temp file first
                if is_remote_result:
                    try:
                        import requests
                        logger.info(f"Downloading remote VTO result for blending: {result_local_path}")
                        r = requests.get(result_local_path)
                        temp_vto = tempfile.NamedTemporaryFile(delete=False, suffix=".jpg")
                        temp_vto.write(r.content)
                        temp_vto.close()
                        result_local_path = temp_vto.name
                        # We should track this for cleanup later if needed, 
                        # but for now we'll let it be.
                    except Exception as download_err:
                        logger.error(f"Failed to download remote result for blending: {download_err}")

                if os.path.exists(result_local_path):
                    timestamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
                    scene_filename = f"scene_{timestamp}.jpg"
                    scene_path = os.path.join(OUTPUTS_DIR, scene_filename)
                    
                    try:
                        from rembg import remove
                        from PIL import Image
                        vto_img = Image.open(result_local_path)
                        vto_nobg = remove(vto_img)
                        vto_nobg_path = result_local_path + ".tmp.png"
                        vto_nobg.save(vto_nobg_path)
                        
                        final_scene_path = await scene_gen.generate_lifestyle_scene(vto_nobg_path, scene_type, scene_path)
                        if final_scene_path:
                            result_local_path = final_scene_path
                            if os.path.exists(vto_nobg_path): os.remove(vto_nobg_path)
                            # If we created a temp download, remove it
                            if is_remote_result and result_local_path != temp_vto.name:
                                if os.path.exists(temp_vto.name): os.remove(temp_vto.name)
                    except Exception as e:
                        logger.error(f"Failed to generate scene blending: {e}")
            
            final_image_url = result_local_path
            
            if result_local_path and isinstance(result_local_path, str):
                if not (result_local_path.startswith("http")):
                    if os.path.exists(result_local_path):
                        filename_base = os.path.basename(result_local_path)
                        timestamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
                        image_filename = f"result_{timestamp}_{filename_base}"
                        if not image_filename.endswith((".png", ".jpg", ".jpeg", ".webp")):
                            image_filename += ".webp"

                        static_path = os.path.join(OUTPUTS_DIR, image_filename)
                        shutil.copy(result_local_path, static_path)
                        final_image_url = f"http://localhost:8000/outputs/{image_filename}"

            result["result_url"] = final_image_url
            if image_filename:
                result["image_filename"] = image_filename

            # 6. AI Styling Advice & Copilot (Feature 3)
            advice = await stylist.get_styling_advice(
                product_title=product_data.get("title", "this item"),
                category=category
            )
            
            copilot_analysis = await stylist.get_copilot_analysis(
                user_photo_path=user_photo_temp.name,
                product_image_path=segmented_path
            )
            
            return {
                "status": "success",
                "product": product_data,
                "result": result,
                "styling_advice": advice,
                "copilot_analysis": copilot_analysis
            }
            
        finally:
            if isinstance(user_photo_temp.name, str) and os.path.exists(user_photo_temp.name):
                os.remove(user_photo_temp.name)

    except Exception as e:
        logger.error(f"Error in start_try_on: {str(e)}")
        return {"status": "error", "message": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
