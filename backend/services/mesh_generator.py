import os
import shutil
import asyncio
import logging
import requests
import time
from typing import Optional, List
from gradio_client import Client, handle_file

logger = logging.getLogger(__name__)

class MeshGeneratorService:
    def __init__(self):
        # API Keys
        self.hf_token = os.environ.get("HF_TOKEN")
        self.stability_key = os.environ.get("STABILITY_API_KEY")
        self.tripo_key = os.environ.get("TRIPO_API_KEY")
        
        # Diagnostic: Log key presence
        logger.info(f"[3D GEN] Service Init: Tripo:{'SET' if self.tripo_key else 'MISSING'}, HF:{'SET' if self.hf_token else 'MISSING'}, Stability:{'SET' if self.stability_key else 'MISSING'}")
        
        # TIER 1: RELIABLE (Tripo AI) - Note: User credits might be low
        self.has_tripo = bool(self.tripo_key)
        
        # TIER 2: HIGH FIDELITY (TRELLIS)
        self.trellis_mirrors = [
            "trellis-community/TRELLIS",
            "microsoft/TRELLIS"
        ]
        
        # TIER 3: PREMIUM TEXTURES (Hunyuan3D-2.1)
        self.premium_mirrors = [
            "tencent/Hunyuan3D-2.1",
            "Ahmad-Sarmad-Ali/3D_Model_AI"
        ]
        
        # TIER 4: STABLE FALLBACKS
        self.stable_fallbacks = [
            "stabilityai/stable-fast-3d"
        ]
        
    async def generate_3d_mesh(self, image_path: str, output_dir: str) -> Optional[str]:
        """
        Converts 2D to 3D with multi-tier failover. 
        Prioritizes Tripo AI for stability, falling back to HF ZeroGPU mirrors.
        """
        if not image_path or not os.path.exists(image_path):
            logger.error(f"[3D GEN] Local image path invalid: {image_path}")
            return None

        abs_image_path = os.path.abspath(image_path)
        logger.info(f"[3D GEN] Starting generation: {abs_image_path}")

        # 0. Check Stability API (Tier 0 - if key is set and others might fail)
        # Actually, let's keep Tripo as T1 if available.

        # 1. Try Tripo AI (Primary Reliable API)
        if self.tripo_key:
            try:
                logger.info("[3D GEN] T1 Attempt (Tripo AI)...")
                result_path = await self._call_tripo_api(abs_image_path, output_dir)
                if result_path and self._validate_glb(result_path):
                    return result_path
            except Exception as e:
                logger.error(f"[3D GEN] T1 Tripo AI failed: {e}")
        else:
            logger.warning("[3D GEN] T1 Skipped: TRIPO_API_KEY not found.")

        # 2. Try TRELLIS Mirrors
        for model_name in self.trellis_mirrors:
            try:
                logger.info(f"[3D GEN] T2 Attempt (TRELLIS): {model_name}")
                result_path = await asyncio.to_thread(self._call_trellis_api, model_name, abs_image_path, output_dir)
                if result_path and self._validate_glb(result_path):
                    return result_path
            except Exception as e:
                logger.error(f"[3D GEN] T2 {model_name} failed: {e}")

        # 3. Try Hunyuan3D-2.1 Mirrors
        for model_name in self.premium_mirrors:
            try:
                logger.info(f"[3D GEN] T3 Attempt (Hunyuan): {model_name}")
                result_path = await asyncio.to_thread(self._call_premium_api, model_name, abs_image_path, output_dir)
                if result_path and self._validate_glb(result_path):
                    return result_path
            except Exception as e:
                logger.error(f"[3D GEN] T3 {model_name} failed: {e}")

        # 4. Try Stability AI Official API
        if self.stability_key:
            try:
                logger.info("[3D GEN] T4 Attempt (Official Stability API)...")
                official_res = await asyncio.to_thread(self._call_official_api, abs_image_path, output_dir)
                if official_res and self._validate_glb(official_res):
                    return official_res
            except Exception as e:
                logger.error(f"[3D GEN] T4 Official API failed: {e}")

        # 5. Try Stable Fallbacks
        for model_name in self.stable_fallbacks:
            try:
                logger.info(f"[3D GEN] T5 Attempt (Stable Fallback): {model_name}")
                result = await asyncio.to_thread(self._call_api, model_name, abs_image_path)
                if result:
                    final_path = self._process_result(result, model_name, abs_image_path, output_dir)
                    if final_path and self._validate_glb(final_path): 
                        return final_path
            except Exception as e:
                logger.error(f"[3D GEN] T5 {model_name} failed: {e}")
        
        logger.error("[3D GEN] All 3D generation methods failed.")
        return None

    async def _call_tripo_api(self, image_path: str, output_dir: str) -> Optional[str]:
        """Tripo AI v2: Upload -> Create Task (image_to_model) -> Poll."""
        try:
            headers = {"Authorization": f"Bearer {self.tripo_key}"}
            
            # 1. Pre-process image (Center & Pad to square for 3D stability)
            processed_path = self._preprocess_for_tripo(image_path) or image_path

            # 2. Upload Image to get Token
            upload_url = "https://api.tripo3d.ai/v2/openapi/upload/sts"
            logger.info("[3D GEN] Tripo: Uploading image to v2.0 API...")
            with open(processed_path, 'rb') as f:
                upload_res = requests.post(upload_url, headers=headers, files={'file': f})
            
            if upload_res.status_code != 200:
                logger.error(f"[3D GEN] Tripo: Upload failed ({upload_res.status_code}) - {upload_res.text}")
                return None
            
            image_token = upload_res.json().get("data", {}).get("image_token")
            if not image_token:
                logger.error(f"[3D GEN] Tripo: No image_token in upload response: {upload_res.text}")
                return None
            
            # 2. Create Task (image_to_model) with v3.0 model for high fidelity
            task_url = "https://api.tripo3d.ai/v2/openapi/task"
            payload = {
                "type": "image_to_model",
                "model_version": "v3.0-20250812", # Upgrade to v3.0
                "file": {
                    "type": os.path.splitext(image_path)[1].replace(".", "") or "jpg",
                    "file_token": image_token
                }
            }
            logger.info("[3D GEN] Tripo: Creating v2.0 task (image_to_model)...")
            task_res = requests.post(task_url, headers=headers, json=payload)
            
            if task_res.status_code != 200:
                logger.info(f"[3D GEN] Tripo Task Creation Raw: {task_res.text}")
                if "credit" in task_res.text.lower():
                    logger.error("[3D GEN] Tripo: QUOTA EXHAUSTED (No credits).")
                return None
            
            task_id = task_res.json().get("data", {}).get("task_id")
            if not task_id:
                logger.error(f"[3D GEN] Tripo: No task_id in response: {task_res.text}")
                return None
            
            logger.info(f"[3D GEN] Tripo: Task submitted (ID: {task_id}). Polling...")

            # 3. Poll for Completion
            start_time = time.time()
            max_wait = 180 
            while time.time() - start_time < max_wait:
                status_url = f"https://api.tripo3d.ai/v2/openapi/task/{task_id}"
                status_resp = requests.get(status_url, headers=headers)
                if status_resp.status_code == 200:
                    data = status_resp.json().get("data", {})
                    status = data.get("status")
                    
                    if status == "success":
                        logger.info("[3D GEN] Tripo: Success! Downloading GLB...")
                        model_url = data.get("output", {}).get("model")
                        if model_url:
                            glb_resp = requests.get(model_url)
                            if glb_resp.status_code == 200:
                                filename = f"mesh_{os.path.basename(image_path)}"
                                if not filename.endswith(".glb"): filename = os.path.splitext(filename)[0] + ".glb"
                                final_path = os.path.join(output_dir, filename)
                                os.makedirs(output_dir, exist_ok=True)
                                with open(final_path, 'wb') as f:
                                    f.write(glb_resp.content)
                                return final_path
                        break
                    elif status == "failed":
                        logger.error(f"[3D GEN] Tripo: Task failed - {status_resp.text}")
                        return None
                    else:
                        progress = data.get("progress", 0)
                        logger.info(f"[3D GEN] Tripo: Processing... {progress}%")
                
                await asyncio.sleep(5)
            
            logger.error("[3D GEN] Tripo: Timeout.")
            return None
        except Exception as e:
            logger.error(f"[3D GEN] Tripo REST v2 error: {e}")
            return None

    def _preprocess_for_tripo(self, image_path: str) -> Optional[str]:
        """Centers and pads image to 1:1 ratio with padding to avoid cropping in 3D."""
        try:
            from PIL import Image, ImageOps
            img = Image.open(image_path)
            
            # If it has alpha, find the content bounding box
            if img.mode == 'RGBA':
                bbox = img.getbbox()
                if bbox:
                    img = img.crop(bbox)
            
            # Pad to square
            w, h = img.size
            max_side = max(w, h)
            # Add 10% padding
            total_side = int(max_side * 1.2)
            
            new_img = Image.new("RGBA" if img.mode == 'RGBA' else "RGB", (total_side, total_side), (0,0,0,0) if img.mode == 'RGBA' else (255,255,255))
            offset = ((total_side - w) // 2, (total_side - h) // 2)
            new_img.paste(img, offset)
            
            # Save to a temp file
            import tempfile
            temp_proc = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
            new_img.save(temp_proc.name, "PNG")
            logger.info(f"[3D GEN] Pre-processed image for Tripo: {temp_proc.name}")
            return temp_proc.name
        except Exception as e:
            logger.error(f"[3D GEN] Image pre-processing failed: {e}")
            return None

    def _call_trellis_api(self, model_name, image_path, output_dir):
        """Unified HIGH FIDELITY call for TRELLIS."""
        return self._do_call_trellis(model_name, image_path, output_dir, self.hf_token)

    def _do_call_trellis(self, model_name, image_path, output_dir, token):
        """Internal implementation of TRELLIS call."""
        client = None
        try:
            logger.info(f"[3D GEN] Initializing client for {model_name}...")
            client = Client(model_name, token=token)
            
            # Discovery for TRELLIS
            api_info = client.view_api(return_format='dict')
            endpoints = [v.get('api_name') for v in api_info.get('named_endpoints', {}).values()]
            logger.info(f"[3D GEN] TRELLIS {model_name} available endpoints: {endpoints}")

            target_api = "/generate_and_extract_glb"
            if target_api not in endpoints:
                # Try to find a similar one
                for e in endpoints:
                    if e and "glb" in e.lower() and "generate" in e.lower():
                        target_api = e
                        break
            
            logger.info(f"[3D GEN] Generating with {model_name} {target_api}...")
            # Default params for TRELLIS
            result = client.predict(
                handle_file(image_path), # 0: Image
                [],    # 1: Multi-images
                0,     # 2: Seed
                7.5,   # 3: SS_Guidance
                12,    # 4: SS_Steps
                3.0,   # 5: SLAT_Guidance
                12,    # 6: SLAT_Steps
                "stochastic", # 7: Algo
                0.95,  # 8: Simplify
                1024,  # 9: Texture Size
                api_name=target_api
            )
            return self._process_result(result, model_name, image_path, output_dir)
        except Exception as e:
            error_str = str(e)
            logger.error(f"[3D GEN] TRELLIS error ({model_name}): {error_str}")
            if token and any(q in error_str.lower() for q in ["quota", "credit", "gpu duration", "sign in"]):
                return self._do_call_trellis(model_name, image_path, output_dir, None)
            return None

    def _do_call_premium(self, model_name, image_path, output_dir, token):
        """Internal implementation of Hunyuan3D-2.1 premium call."""
        client = None
        try:
            logger.info(f"[3D GEN] Initializing client for {model_name}...")
            client = Client(model_name, token=token)
            
            # STAGE 1: Shape Generation
            logger.info(f"[3D GEN] Hunyuan STAGE 1: Sculpting...")
            shape_res = client.predict(
                None,                  # 0: caption (MUST BE NONE FOR IMG-TO-3D)
                handle_file(image_path), # 1: image
                None, None, None, None, # 2,3,4,5: MV images
                30,    # 6: steps
                5.0,   # 7: guidance_scale
                1234,  # 8: seed
                256,   # 9: octree_resolution
                True,  # 10: rembg
                15000, # 11: num_chunks
                True,  # 12: randomize_seed
                api_name="/shape_generation"
            )
            
            if not isinstance(shape_res, (list, tuple)) or len(shape_res) < 2:
                logger.error(f"[3D GEN] Hunyuan STAGE 1 failed: Result unexpected type {type(shape_res)}")
                return None
                
            mesh_f1 = shape_res[0]
            mesh_f2 = shape_res[1]
            if isinstance(mesh_f1, dict): mesh_f1 = mesh_f1.get("path")
            if isinstance(mesh_f2, dict): mesh_f2 = mesh_f2.get("path")

            # STAGE 2: Texture & Export
            logger.info(f"[3D GEN] Hunyuan STAGE 2: Texturing...")
            export_res = client.predict(
                handle_file(mesh_f1) if mesh_f1 else None, 
                handle_file(mesh_f2) if mesh_f2 else None,
                "glb", False, True, 10000,
                api_name="/on_export_click"
            )
            return self._process_result(export_res, model_name, image_path, output_dir)
        except Exception as e:
            error_str = str(e)
            logger.error(f"[3D GEN] Hunyuan error ({model_name}): {error_str}")
            if token and any(q in error_str.lower() for q in ["quota", "credit", "gpu duration", "sign in"]):
                return self._do_call_premium(model_name, image_path, output_dir, None)
            return None

    def _do_call_fast(self, model_name, image_path, token):
        """Internal implementation of fallbacks (SF3D)."""
        client = None
        try:
            logger.info(f"[3D GEN] Initializing fallback client for {model_name}...")
            client = Client(model_name, token=token)
            
            # SF3D discovery loop
            for api in ["/run_button", "/lambda", "/generate", "/requires_bg_remove"]:
                try:
                    if api == "/run_button":
                        logger.info(f"[3D GEN] Trying SF3D /run_button (Full params)...")
                        # Params: input_image, foreground_ratio, remesh_option, vertex_count, texture_size
                        return client.predict(handle_file(image_path), 0.85, 'None', -1, 1024, api_name=api)
                    elif api == "/lambda":
                        logger.info(f"[3D GEN] Trying SF3D /lambda (Simple)...")
                        return client.predict(handle_file(image_path), api_name=api)
                    elif api == "/requires_bg_remove":
                        logger.info(f"[3D GEN] Trying SF3D /requires_bg_remove...")
                        return client.predict(handle_file(image_path), 0.85, api_name=api)
                    else:
                        logger.info(f"[3D GEN] Trying generic endpoint {api}...")
                        return client.predict(handle_file(image_path), api_name=api)
                except Exception as e:
                    logger.debug(f"[3D GEN] Endpoint {api} failed: {e}")
                    continue
            
            logger.warning(f"[3D GEN] SF3D discovery failed for {model_name}. No valid endpoint worked.")
            return None
        except Exception as e:
            error_str = str(e)
            logger.error(f"[3D GEN] Fallback error ({model_name}): {error_str}")
            if token and any(q in error_str.lower() for q in ["quota", "credit", "gpu duration", "sign in"]):
                return self._do_call_fast(model_name, image_path, None)
            return None

    def _call_premium_api(self, model_name, image_path, output_dir):
        """Unified PREMIUM call for Hunyuan3D-2.1."""
        return self._do_call_premium(model_name, image_path, output_dir, self.hf_token)

    def _call_api(self, model_name, image_path):
        """Unified FALLBACK call for stable models."""
        return self._do_call_fast(model_name, image_path, self.hf_token)

    def _validate_glb(self, path: str) -> bool:
        """Ensures the generated GLB is valid and high-fidelity."""
        if not path or not os.path.exists(path): return False
        size_kb = os.path.getsize(path) / 1024
        if size_kb < 100:
            logger.warning(f"[3D GEN] FAILED: File too small ({size_kb:.1f} KB).")
            return False
        logger.info(f"[3D GEN] VALID: {size_kb:.1f} KB")
        return True

    def _process_result(self, result, model_name, abs_image_path, output_dir):
        """Common result processing logic for all 3D mirrors."""
        glb_path = self._find_glb(result)
        if glb_path and isinstance(glb_path, str) and os.path.exists(glb_path):
            os.makedirs(output_dir, exist_ok=True)
            filename = f"mesh_{os.path.basename(abs_image_path)}"
            if not filename.endswith(".glb"): filename = os.path.splitext(filename)[0] + ".glb"
            final_path = os.path.join(output_dir, filename)
            shutil.copy2(glb_path, final_path)
            return final_path
        return None

    def _find_glb(self, data):
        """Recursively search for GLB/GLTF paths in API responses."""
        if isinstance(data, str) and (data.endswith(".glb") or data.endswith(".gltf")):
            return data
        if isinstance(data, dict):
            if "path" in data and isinstance(data["path"], str) and (data["path"].endswith(".glb") or data["path"].endswith(".gltf")):
                return data["path"]
            for v in data.values():
                res = self._find_glb(v)
                if res: return res
        if isinstance(data, (list, tuple)):
            for item in data:
                res = self._find_glb(item)
                if res: return res
        return None

    def _call_official_api(self, image_path, output_dir):
        """Official Stability AI API fallback."""
        try:
            url = "https://api.stability.ai/v2beta/3d/stable-fast-3d"
            logger.info(f"[3D GEN] Sending request to Official Stability API: {url}")
            with open(image_path, "rb") as f:
                response = requests.post(
                    url, 
                    headers={
                        "authorization": f"Bearer {self.stability_key}",
                        "accept": "model/gltf-binary"
                    },
                    files={"image": f}, 
                    data={"texture_resolution": 1024, "foreground_ratio": 0.85}
                )
            
            if response.status_code == 200:
                final_path = os.path.join(output_dir, f"mesh_{os.path.basename(image_path)}")
                if not final_path.endswith(".glb"): final_path = os.path.splitext(final_path)[0] + ".glb"
                os.makedirs(output_dir, exist_ok=True)
                with open(final_path, "wb") as f: f.write(response.content)
                logger.info(f"[3D GEN] Official Stability API Success: {final_path}")
                return final_path
            else:
                logger.error(f"[3D GEN] Official Stability API failed ({response.status_code}): {response.text}")
        except Exception as e:
            logger.error(f"[3D GEN] Official API error: {e}")
        return None
