import os
import json
import logging
from typing import List, Dict, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class ClosetDBService:
    def __init__(self):
        self.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.db_path = os.path.join(self.base_dir, "closet_db.json")
        self._ensure_db()

    def _ensure_db(self):
        if not os.path.exists(self.db_path):
            with open(self.db_path, "w") as f:
                json.dump({"items": []}, f)

    def add_item(self, product_data: Dict):
        """Adds a product to the closet if it doesn't already exist by URL."""
        try:
            db = self.get_closet()
            url = product_data.get("original_url")
            
            # Check if exists
            if any(item["original_url"] == url for item in db["items"]):
                logger.info(f"[CLOSET] Item already exists: {url}")
                return

            item = {
                "id": f"item_{int(datetime.now().timestamp())}",
                "title": product_data.get("title"),
                "main_image_url": product_data.get("main_image_url"),
                "original_url": url,
                "category": product_data.get("category", "Uncategorized"),
                "added_at": datetime.now().isoformat()
            }
            
            db["items"].insert(0, item) # Newest first
            with open(self.db_path, "w") as f:
                json.dump(db, f, indent=4)
            logger.info(f"[CLOSET] Item added: {item['title']}")
        except Exception as e:
            logger.error(f"[CLOSET] Failed to add item: {e}")

    def get_closet(self) -> Dict:
        try:
            with open(self.db_path, "r") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"[CLOSET] Failed to read db: {e}")
            return {"items": []}

    def clear_closet(self):
        with open(self.db_path, "w") as f:
            json.dump({"items": []}, f)
        logger.info("[CLOSET] Database cleared.")
