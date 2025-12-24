import asyncio
import os
import sys

# Add backend to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), 'backend')))

from backend.services.mesh_generator import MeshGeneratorService

async def verify_stabilized_pipeline():
    print("🚀 Starting 3D Pipeline Stabilization Verification...")
    service = MeshGeneratorService()
    
    # We'll use the existing sample image
    image_path = "backend/outputs/result_image.webp"
    output_dir = "backend/outputs"
    
    if not os.path.exists(image_path):
        print(f"❌ Sample image missing: {image_path}")
        return

    print(f"🔄 Attempting high-fidelity generation with fallbacks...")
    try:
        # Note: This might take several minutes if it hits quotas and falls back
        # We'll run it and see the logs in real-time if we were in a shell, 
        # but here we'll just wait for the result.
        result = await service.generate_3d_mesh(image_path, output_dir)
        
        if result:
            size_mb = os.path.getsize(result) / (1024 * 1024)
            print(f"✅ SUCCESS! Generated mesh: {result}")
            print(f"📊 Final File Size: {size_mb:.2f} MB")
            if size_mb > 1:
                print("✨ Verification PASSED: High-quality textured mesh produced.")
            else:
                print("⚠️  Verification WARNING: Mesh produced but size is suspicious (< 1MB).")
        else:
            print("❌ FAILURE: All mirrors and fallbacks failed.")
            
    except Exception as e:
        print(f"❌ ERROR unexpected: {e}")

if __name__ == "__main__":
    asyncio.run(verify_stabilized_pipeline())
