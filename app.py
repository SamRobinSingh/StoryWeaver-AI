import streamlit as st
from PIL import Image
import google.generativeai as genai
from elevenlabs.client import ElevenLabs
import io

# --- Page Configuration (MUST be the first Streamlit command) ---
st.set_page_config(layout="wide", page_title="StoryWeaver AI")

# --- Model Selection Logic ---
# This chooses the model based on your secrets.toml file
if st.secrets.get("USE_HACKATHON_MODEL", True): # Defaults to using the hackathon model
    st.info("🚀 Using Hackathon Model: Gemini 2.5 Flash Image Preview")
    MODEL_NAME = "gemini-2.5-flash-image-preview"
else:
    st.info("⚙️ Using Standard Model: Gemini 1.5 Flash")
    MODEL_NAME = "gemini-1.5-flash"
    
# Use the selected model for all tasks
GENERATION_MODEL_NAME = MODEL_NAME
EDITING_MODEL_NAME = MODEL_NAME


# --- API Key Setup ---
# This block reads the keys from your .streamlit/secrets.toml file
try:
    genai.configure(api_key=st.secrets["GOOGLE_API_KEY"])
    elevenlabs_client = ElevenLabs(api_key=st.secrets["ELEVENLABS_API_KEY"])
except (KeyError, FileNotFoundError):
    st.error("🚨 API Keys not found! Please create a .streamlit/secrets.toml file with your GOOGLE_API_KEY and ELEVENLABS_API_KEY.")
    st.stop()

# --- Gemini Model Initialization ---
generation_model = genai.GenerativeModel(GENERATION_MODEL_NAME)
editing_model = genai.GenerativeModel(EDITING_MODEL_NAME)

# --- Session State Initialization ---
if 'story_data' not in st.session_state:
    st.session_state.story_data = None
if 'narration_audio' not in st.session_state:
    st.session_state.narration_audio = None
if 'generating' not in st.session_state:
    st.session_state.generating = False

# --- Backend Functions ---

def generate_character(prompt):
    """Generates a character sheet using Gemini."""
    character_prompt = f"""
    Create a character reference sheet for a children's storybook.
    The character is based on this description: '{prompt}'.
    The style should be friendly, simple, and illustrative.
    Show the character in a neutral pose with a white background.
    """
    try:
        response = generation_model.generate_content(character_prompt)
        return Image.open(io.BytesIO(response.parts[0].blob.data))
    except Exception as e:
        st.error(f"Error generating character: {e}")
        return None

def generate_story_panels(prompt, character_image):
    """Generates story scenes and images."""
    story_beats_prompt = f"""
    Based on this children's story idea: '{prompt}', create exactly 4 simple, descriptive scenes.
    Each scene should be a single, concise sentence.
    Output ONLY as a numbered list. Do not add any other text.
    """
    try:
        response = generation_model.generate_content(story_beats_prompt)
        scenes = [line.strip() for line in response.text.split('\n') if line.strip() and line[0].isdigit()]
    except Exception as e:
        st.error(f"Error generating story beats text: {e}")
        return None

    panels = []
    for i, scene_text in enumerate(scenes):
        image_prompt = f"Create an illustration for a children's storybook in a consistent style. Scene: {scene_text.split('. ', 1)[-1]}"
        try:
            response = generation_model.generate_content([image_prompt, character_image])
            panel_image = Image.open(io.BytesIO(response.parts[0].blob.data))
            panels.append({"image": panel_image, "text": scene_text})
        except Exception as e:
            st.error(f"Error generating panel image {i+1}: {e}")
            continue
    return panels

def edit_panel_image(original_image, edit_prompt):
    """Edits a panel image using natural language."""
    try:
        response = editing_model.generate_content([f"Edit this image: {edit_prompt}", original_image])
        return Image.open(io.BytesIO(response.parts[0].blob.data))
    except Exception as e:
        st.error(f"Error editing image: {e}")
        return original_image

def narrate_story(full_story_text):
    """Generates narration using ElevenLabs."""
    try:
        audio = elevenlabs_client.generate(
            text=full_story_text,
            voice="Rachel", 
            model="eleven_multilingual_v2"
        )
        return audio
    except Exception as e:
        st.error(f"Error generating narration: {e}")
        return None

# --- UI Layout ---

st.title("📖 StoryWeaver AI ✨")
st.markdown("Turn your ideas into illustrated, narrated storybooks in seconds. Powered by Gemini & ElevenLabs.")

st.divider()

col1, col2 = st.columns([2, 1])

with col1:
    prompt = st.text_area(
        "Enter your story idea:",
        "A brave little fox named Finn who builds a rocket ship to visit the moon made of cheese.",
        height=100
    )
    generate_button = st.button(" weaving your tale...", type="primary", use_container_width=True, disabled=st.session_state.generating)

if generate_button:
    if not prompt:
        st.warning("Please enter a story idea!")
    else:
        st.session_state.generating = True
        st.session_state.story_data = None
        st.session_state.narration_audio = None
        with st.spinner("Let's begin the adventure..."):
            character_img = generate_character(prompt)
            if character_img:
                story_panels = generate_story_panels(prompt, character_img)
                if story_panels:
                    st.session_state.story_data = {
                        "character": character_img,
                        "panels": story_panels
                    }
        st.session_state.generating = False
        st.rerun()

st.divider()

if st.session_state.story_data:
    st.subheader("Your Magical Storybook")
    
    panels = st.session_state.story_data["panels"]
    
    for i, panel in enumerate(panels):
        img_col, text_col = st.columns([1, 2])
        
        with img_col:
            st.image(panel["image"], use_column_width=True, caption=f"Page {i+1}")

        with text_col:
            st.markdown(f"**Page {i+1}:** {panel['text']}")
            
            edit_prompt = st.text_input(f"✨ Add a magic touch to this page:", key=f"edit_{i}", placeholder="e.g., 'add a friendly purple alien waving'")
            if st.button("Update Page", key=f"edit_button_{i}"):
                if edit_prompt:
                    with st.spinner("Remixing your story..."):
                        new_image = edit_panel_image(panel["image"], edit_prompt)
                        st.session_state.story_data["panels"][i]["image"] = new_image
                        st.rerun()
            st.markdown("---")

    full_text = " ".join([p["text"] for p in panels])
    if st.button("🎧 Read the Story Aloud", use_container_width=True):
        with st.spinner("Warming up the narrator's voice..."):
            audio_data = narrate_story(full_text)
            if audio_data:
                st.session_state.narration_audio = audio_data

    if st.session_state.narration_audio:
        st.audio(st.session_state.narration_audio, format='audio/mpeg')

elif not st.session_state.generating:
    st.info("Enter a story idea above and click ' weave your tale...' to get started!")