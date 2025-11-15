import os
import io
from PIL import Image
import rawpy # Required for reading .cr2 files
from pathlib import Path

# --- Configuration ---
# Maximum file size allowed for the output PNG (30 MB)
MAX_SIZE_BYTES = 30 * 1024 * 1024 
# Directory to scan (current directory where the script is run)
TARGET_DIR = Path('.')
# Directory where resized PNG files will be saved
OUTPUT_DIR = TARGET_DIR / "converted_pngs"
# Reduction factor for resizing when the file is too large
RESIZE_FACTOR = 0.9  
# The RAW file extensions to target
TARGET_EXTENSIONS = ('.cr2',) # Canon Raw Image File

def check_and_resize_to_png(cr2_path: Path):
    """
    Converts a CR2 file to a processed PNG. If the PNG is larger than 
    MAX_SIZE_BYTES, it reduces the image dimensions until the size limit is met.
    """
    print(f"\nProcessing: {cr2_path.name}")
    
    # Define the output path
    output_filename = cr2_path.stem + ".png"
    output_path = OUTPUT_DIR / output_filename

    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        # 1. Open the CR2 raw image using rawpy
        # We use rawpy to process the raw data into a standard RGB array (Numpy array)
        with rawpy.imread(str(cr2_path)) as raw:
            # postprocess() performs demosaicing, color correction, and tone mapping
            rgb_array = raw.postprocess(
                # Use standard options for good quality:
                gamma=(2.2, 4.5), # Standard gamma curve for sRGB
                no_auto_bright=False, # Let rawpy handle brightness
                output_color=rawpy.ColorSpace.sRGB,
                output_bps=8 # Output 8-bit per channel for standard PNG
            )
        
        # Convert the NumPy array (RGB data) into a PIL Image object
        img = Image.fromarray(rgb_array)

        # 2. Prepare the in-memory buffer for size checks
        current_img = img
        current_size = -1
        resize_count = 0

        # Loop until the file size is under the limit
        while current_size > MAX_SIZE_BYTES or current_size == -1:
            # Use an in-memory byte buffer to check file size before saving to disk
            byte_arr = io.BytesIO()
            
            # Save the current version of the image to the buffer as PNG
            current_img.save(byte_arr, format='PNG')
            
            current_size = byte_arr.tell()
            
            if current_size > MAX_SIZE_BYTES:
                resize_count += 1
                
                # Calculate new dimensions
                new_width = int(current_img.width * RESIZE_FACTOR)
                new_height = int(current_img.height * RESIZE_FACTOR)
                
                print(f"  - Size: {current_size / (1024 * 1024):.2f} MB (TOO LARGE). Resizing to {new_width}x{new_height}...")
                
                # Resize and prepare for the next loop iteration
                # LANCZOS is a high-quality resampling filter
                current_img = current_img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                
                # Safety break to prevent infinite resizing on tiny images
                if new_width < 100 or new_height < 100:
                    print("  - WARNING: Image dimensions became too small. Saving at current size.")
                    break
            else:
                if resize_count == 0:
                    print(f"  - Size: {current_size / (1024 * 1024):.2f} MB. (OK)")
                else:
                    print(f"  - Final Size: {current_size / (1024 * 1024):.2f} MB. (OK after {resize_count} resizes)")

        # 3. Save the final (potentially resized) image to the disk
        current_img.save(output_path, format='PNG')
        
        print(f"  - Successfully converted and saved to: {output_path}")

    except rawpy.RawPyError as e:
        print(f"  - RAWPY ERROR processing {cr2_path.name}. Could not decode the raw file: {e}")
    except Exception as e:
        print(f"  - GENERIC ERROR processing {cr2_path.name}: {e}")

def main():
    """Main function to find and process all CR2 files."""
    
    print("--- CR2 to PNG Converter ---")
    print(f"Targeting directory: {TARGET_DIR.resolve()}")
    print(f"Maximum output PNG size: {MAX_SIZE_BYTES / (1024 * 1024):.2f} MB")
    print(f"Output will be saved to: {OUTPUT_DIR.resolve()}")

    # Find all CR2 files (case-insensitive)
    cr2_files = [
        f for f in TARGET_DIR.iterdir() 
        if f.is_file() and f.suffix.lower() in TARGET_EXTENSIONS
    ]

    if not cr2_files:
        print("\nNo .cr2 files found in the current directory.")
        print("Please place your Canon raw files in this directory to begin conversion.")
        return

    for cr2_file in cr2_files:
        check_and_resize_to_png(cr2_file)

    print("\n--- Conversion Complete ---")

if __name__ == "__main__":
    main()