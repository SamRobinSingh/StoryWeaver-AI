import google.generativeai as genai
from PIL import Image
import io

API_KEY = "AIzaSyCGoTaXRRSyhfPk3cZVmRuPDPm5PaPIv2A"

MODEL_NAME = "gemini-2.5-flash-image-preview"

OUTPUT_FILENAME = "output_image.png"

try:
    genai.configure(api_key=API_KEY)

    model = genai.GenerativeModel(MODEL_NAME)
    print(f"✅ Model '{MODEL_NAME}' initialized.")

    prompt = "A high-quality, vibrant watercolor painting of a friendly fox astronaut."
    print(f"🚀 Sending prompt to Gemini: '{prompt}'")

    response = model.generate_content(prompt)
    print("✅ Image data received from Gemini.")

    image_data = response.parts[0].blob.data

    image = Image.open(io.BytesIO(image_data))

    image.save(OUTPUT_FILENAME)
    
    print(f"\n🎉 Success! Image saved as '{OUTPUT_FILENAME}' in your project folder.")

except Exception as e:
    print(f"\n❌ An error occurred: {e}")