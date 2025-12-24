import os
import cv2
import numpy as np
import logging
from typing import Optional

logger = logging.getLogger(__name__)

class SceneGeneratorService:
    def __init__(self):
        self.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.bg_dir = os.path.join(self.base_dir, "assets", "backgrounds")
        
        # Available scenes
        self.scenes = {
            "urban": "urban_street.png",
            "nature": "nature.png",
            "studio": "studio.png"
        }

    async def generate_lifestyle_scene(self, person_img_path: str, scene_type: str, output_path: str) -> Optional[str]:
        """
        Blends a person (with transparency) into a selected lifestyle background.
        """
        try:
            if scene_type not in self.scenes:
                logger.warning(f"[SCENE GEN] Unknown scene type: {scene_type}. Defaulting to studio.")
                scene_type = "studio"

            bg_path = os.path.join(self.bg_dir, self.scenes[scene_type])
            if not os.path.exists(bg_path):
                logger.error(f"[SCENE GEN] Background not found: {bg_path}")
                return None

            # Load images
            # person_img should be a segmented PNG (RGBA)
            person = cv2.imread(person_img_path, cv2.IMREAD_UNCHANGED)
            background = cv2.imread(bg_path)

            if person is None or background is None:
                logger.error("[SCENE GEN] Failed to load person or background image.")
                return None

            # 1. Resize background to a standard height if needed (e.g. 1024)
            target_h = 1024
            h_bg, w_bg = background.shape[:2]
            ratio_bg = target_h / h_bg
            background = cv2.resize(background, (int(w_bg * ratio_bg), target_h))
            h_bg, w_bg = background.shape[:2]

            # 2. Resize person to fit nicely in 
            # We want the person to occupy about 75-80% of the height
            h_p, w_p = person.shape[:2]
            target_p_h = int(h_bg * 0.85)
            ratio_p = target_p_h / h_p
            person = cv2.resize(person, (int(w_p * ratio_p), target_p_h))
            h_p, w_p = person.shape[:2]

            # 3. Position: Centered horizontally at the bottom
            y_offset = h_bg - h_p
            x_offset = (w_bg - w_p) // 2

            # 4. Alpha Blending
            # If person image doesn't have 4 channels, it might just be the VTO result (RGB)
            if person.shape[2] == 3:
                # No transparency, just center and paste (cheap fallback)
                background[y_offset:y_offset+h_p, x_offset:x_offset+w_p] = person
            else:
                # Proper alpha blending
                alpha_p = person[:, :, 3] / 255.0
                alpha_bg = 1.0 - alpha_p

                for c in range(0, 3):
                    background[y_offset:y_offset+h_p, x_offset:x_offset+w_p, c] = (
                        alpha_p * person[:, :, c] +
                        alpha_bg * background[y_offset:y_offset+h_p, x_offset:x_offset+w_p, c]
                    )

            # Save result
            cv2.imwrite(output_path, background)
            logger.info(f"[SCENE GEN] Lifestyle scene generated: {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"[SCENE GEN] Scene generation failed: {e}")
            return None
