import asyncio
from playwright.async_api import async_playwright
import logging
from typing import Dict, Optional

# logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ScraperService:
    def __init__(self):
        self.playwright = None
        self.browser = None

    async def start(self):
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=True,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-setuid-sandbox"
            ]
        )

    async def stop(self):
        try:
            if self.browser:
                await self.browser.close()
            if self.playwright:
                await self.playwright.stop()
        except Exception as e:
            logger.debug(f"Graceful shutdown info: {e}")

    async def extract_product_data(self, url: str) -> Dict[str, Optional[str]]:
        if not url:
            return {"error": "Product URL is empty"}
            
        # Normalize URL: prepend https:// if protocol is missing
        if not url.startswith(("http://", "https://")):
            logger.info(f"Normalizing URL (adding https://): {url}")
            url = f"https://{url}"

        if not self.browser:
            await self.start()
        
        # User-agent and extra options to avoid bot detection
        context = await self.browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 1080},
            extra_http_headers={
                "Accept-Language": "en-US,en;q=0.9",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
                "Referer": "https://www.google.com/"
            }
        )
        page = await context.new_page()
        
        try:
            logger.info(f"Navigating to {url}")
            # Use 'domcontentloaded' instead of 'networkidle' to avoid hanging on ads/trackers
            await page.goto(url, wait_until="domcontentloaded", timeout=60000)
            
            # Additional wait for main content to be likely present
            try:
                # Wait for any of these common selectors to appear (fast check)
                await page.wait_for_selector("#landingImage, #imgBlkFront, #main-image, .main-image, #pdp-main-image", timeout=5000)
            except:
                logger.info("Timeout waiting for specific selectors, proceeding anyway...")
                # Allow a small grace period for dynamic content
                await asyncio.sleep(2)
            # Check for Access Denied or Bot Interstitials
            page_content = await page.content()
            
            # Specialized check for Amazon/Zara etc.
            if any(x in page_content for x in ["Access Denied", "Permission Denied", "api-services@amazon.com", "To discuss automated access"]):
                logger.warning("Site challenge detected, attempting to find a 'Continue' button...")
                # Try to find and click a "Continue shopping" button which sometimes bypasses the simple check
                continue_btn = await page.query_selector("a:text('Continue shopping'), button:text('Continue shopping')")
                if continue_btn:
                    await continue_btn.click()
                    await asyncio.sleep(3)
                    page_content = await page.content()
                else:
                    logger.error("Site blocked our scraper and no simple bypass found.")
                    return {"status": "error", "message": "Site blocked access. Try a different retailer like Amazon (search result page) or Tommie Copper."}

            # Handle common interstitials
            try:
                for btn_text in ["Continue shopping", "I agree", "Accept All"]:
                    btn = await page.get_by_text(btn_text).first
                    if await btn.is_visible():
                        await btn.click()
                        await asyncio.sleep(1)
            except:
                pass

            title = await page.title()
            main_image = None
            
            # Strategy 1: OpenGraph Image
            try:
                main_image = await page.get_attribute("meta[property='og:image']", "content", timeout=2000)
            except:
                pass
            
            # Strategy 2: Site-Specific Selectors (Expanded)
            if not main_image:
                selectors = [
                    "#landingImage",        # Amazon
                    "#imgBlkFront",         # Amazon Books
                    "#main-image",          # Generic
                    ".main-image",          # Generic
                    ".product-main-image",   # Generic
                    "[data-main-image]",    # Generic
                    "#pdp-main-image",      # Macy's/General
                    ".primary-image",       # General
                    ".product-image-main",   # General
                    "img[data-srcset]",     # Lazy loaded
                    "img.main-img",         # General
                    "[data-testid='product-image']" # Standard
                ]
                for selector in selectors:
                    try:
                        element = await page.query_selector(selector)
                        if element:
                            # Try data-a-dynamic-image for Amazon high-res (often contains 1000px+ originals)
                            dynamic_data = await element.get_attribute("data-a-dynamic-image")
                            if dynamic_data:
                                try:
                                    import json
                                    img_map = json.loads(dynamic_data)
                                    # Pick the largest image URL
                                    main_image = max(img_map.items(), key=lambda x: x[1][0] * x[1][1])[0]
                                    if main_image: break
                                except:
                                    pass

                            # Try data-src or data-srcset first for lazy images
                            main_image = await element.get_attribute("data-src") or \
                                         await element.get_attribute("data-srcset") or \
                                         await element.get_attribute("src")
                            
                            if main_image: 
                                if " " in main_image: # Handle srcset
                                    main_image = main_image.split(" ")[0]
                                
                                # Amazon Specific Cleanup: Strip resolution suffixes like _AC_SX569_ or _SR38,50_
                                # These suffixes usually come between the filename and extension
                                import re
                                main_image = re.sub(r'\._AC_.*?\.', '.', main_image)
                                main_image = re.sub(r'\._SR.*?\.', '.', main_image)
                                main_image = re.sub(r'\._SX.*?\.', '.', main_image)
                                main_image = re.sub(r'\._SY.*?\.', '.', main_image)
                                
                                break
                    except:
                        continue
            
            # Strategy 3: Largest Image Fallback (More aggressive filtering)
            if not main_image:
                images = await page.query_selector_all("img")
                largest_area = 0
                for img in images:
                    try:
                        src = await img.get_attribute("src")
                        if not src or any(x in src.lower() for x in ["icon", "logo", "pixel", "tracking", "sprite", "loader"]):
                            continue
                        
                        box = await img.bounding_box()
                        if box:
                            area = box['width'] * box['height']
                            if area > largest_area and area > 15000: # Min ~125x125
                                largest_area = area
                                main_image = src
                    except:
                        continue
            
            # Clean up URL (relative to absolute)
            if main_image and main_image.startswith("//"):
                main_image = "https:" + main_image
            elif main_image and main_image.startswith("/"):
                from urllib.parse import urljoin
                main_image = urljoin(url, main_image)

            return {
                "title": title,
                "main_image_url": main_image,
                "original_url": url
            }
        except Exception as e:
            logger.error(f"Error scraping {url}: {str(e)}")
            return {"error": str(e)}
        finally:
            await page.close()
            await context.close()

# Quick test if run directly
if __name__ == "__main__":
    async def test():
        scraper = ScraperService()
        data = await scraper.extract_product_data("https://www.zara.com/share/-p07534431.html")
        print(data)
        await scraper.stop()
    
    asyncio.run(test())
