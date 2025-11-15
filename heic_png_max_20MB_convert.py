import os
import io
from PIL import Image
from pillow_heif import register_heif_opener
from pathlib import Path

# --- Configuration ---
# Register HEIF opener so Pillow can read .heic files
register_heif_opener()

# Maximum file size allowed for the output PNG (20 MB)
MAX_SIZE_BYTES = 20 * 1024 * 1024 
# Directory to scan (current directory where the script is run)
TARGET_DIR = Path('.')
# Directory where resized PNG files will be saved
OUTPUT_DIR = TARGET_DIR / "converted_pngs"
# Reduction factor for resizing when the file is too large
RESIZE_FACTOR = 0.9  

def check_and_resize_to_png(heic_path: Path):
    """
    Converts a HEIC/HEIF file to PNG. If the PNG is larger than MAX_SIZE_BYTES,
    it reduces the image dimensions until the size limit is met.
    """
    print(f"\nProcessing: {heic_path.name}")
    
    # Define the output path
    output_filename = heic_path.stem + ".png"
    output_path = OUTPUT_DIR / output_filename

    try:
        # 1. Open the HEIC/HEIF image
        img = Image.open(heic_path)

        # 2. Prepare the in-memory buffer for size checks
        # We start by trying to save the original size
        current_img = img
        current_size = -1
        
        resize_count = 0

        # Loop until the file size is under the limit
        while current_size > MAX_SIZE_BYTES or current_size == -1:
            # Use an in-memory byte buffer to check file size before saving to disk
            byte_arr = io.BytesIO()
            
            # Save the current version of the image to the buffer as PNG
            # PNG is lossless, so size reduction must come from resolution scaling
            current_img.save(byte_arr, format='PNG')
            
            current_size = byte_arr.tell()
            
            if current_size > MAX_SIZE_BYTES:
                resize_count += 1
                
                # Calculate new dimensions
                new_width = int(current_img.width * RESIZE_FACTOR)
                new_height = int(current_img.height * RESIZE_FACTOR)
                
                print(f"  - Size: {current_size / (1024 * 1024):.2f} MB (TOO LARGE). Resizing to {new_width}x{new_height}...")
                
                # Resize and prepare for the next loop iteration
                current_img = current_img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                
                # If image dimensions become too small, break the loop to prevent infinite resize
                if new_width < 100 or new_height < 100:
                    print("  - WARNING: Image dimensions became too small. Saving at current size.")
                    break
            else:
                if resize_count == 0:
                    print(f"  - Size: {current_size / (1024 * 1024):.2f} MB. (OK)")
                else:
                    print(f"  - Final Size: {current_size / (1024 * 1024):.2f} MB. (OK after {resize_count} resizes)")

        # 3. Save the final (potentially resized) image to the disk
        output_path.parent.mkdir(parents=True, exist_ok=True)
        current_img.save(output_path, format='PNG')
        
        print(f"  - Successfully converted and saved to: {output_path}")

    except Exception as e:
        print(f"  - ERROR processing {heic_path.name}: {e}")

def main():
    """Main function to find and process all HEIC files."""
    
    print("--- HEIC to PNG Converter ---")
    print(f"Targeting directory: {TARGET_DIR.resolve()}")
    print(f"Maximum output PNG size: {MAX_SIZE_BYTES / (1024 * 1024):.2f} MB")
    print(f"Output will be saved to: {OUTPUT_DIR.resolve()}")

    # Find all HEIC and HEIF files (case-insensitive)
    heic_files = [
        f for f in TARGET_DIR.iterdir() 
        if f.is_file() and f.suffix.lower() in ('.heic', '.heif')
    ]

    if not heic_files:
        print("\nNo .heic or .heif files found in the current directory.")
        return

    for heic_file in heic_files:
        check_and_resize_to_png(heic_file)

    print("\n--- Conversion Complete ---")

if __name__ == "__main__":
    main()