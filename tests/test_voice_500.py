
import requests
import os

# Base URL for the backend
BASE_URL = "http://localhost:8000"

def test_voice_process():
    print("Testing /voice/process endpoint...")
    
    # We need a small audio file or mock one. 
    # Since I don't have one easily, I'll try to find one in the project or create a dummy .wav if possible.
    # Actually, I'll just check if I can reach the endpoint with a malformed request first to see if it even responds.
    
    # Let's try to send a real-ish request if we can find any file in the backend.
    # Searching for any .m4a or .wav
    audio_files = []
    for root, dirs, files in os.walk("."):
        for file in files:
            if file.endswith((".m4a", ".wav", ".mp3", ".ogg")):
                audio_files.append(os.path.join(root, file))
    
    if not audio_files:
        print("No audio files found to test with. Creating a dummy one...")
        with open("dummy.wav", "wb") as f:
            f.write(b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x44\xac\x00\x00\x44\xac\x00\x00\x01\x00\x08\x00data\x00\x00\x00\x00")
        audio_files.append("dummy.wav")

    file_path = audio_files[0]
    print(f"Using file: {file_path}")
    
    with open(file_path, "rb") as f:
        files = {"file": (os.path.basename(file_path), f, "audio/wav")}
        data = {"preferred_language": "ta"}
        
        try:
            response = requests.post(f"{BASE_URL}/voice/process", files=files, data=data)
            print(f"Status Code: {response.status_code}")
            print(f"Response: {response.text}")
        except Exception as e:
            print(f"Request failed: {e}")

if __name__ == "__main__":
    test_voice_process()
