
import requests
import struct
import os

BASE_URL = "http://localhost:8000"

def create_minimal_wav():
    """Create a valid minimal WAV file with 0.5 seconds of silence"""
    sample_rate = 16000
    num_channels = 1
    bits_per_sample = 16
    duration_seconds = 0.5
    num_samples = int(sample_rate * duration_seconds)
    
    # PCM silence data
    pcm_data = b'\x00\x00' * num_samples
    
    # WAV header
    data_size = len(pcm_data)
    header = struct.pack('<4sI4s4sIHHIIHH4sI',
        b'RIFF',
        36 + data_size,  # ChunkSize
        b'WAVE',
        b'fmt ',
        16,              # SubChunk1Size
        1,               # AudioFormat (PCM)
        num_channels,
        sample_rate,
        sample_rate * num_channels * bits_per_sample // 8,  # ByteRate
        num_channels * bits_per_sample // 8,               # BlockAlign
        bits_per_sample,
        b'data',
        data_size
    )
    return header + pcm_data

def test_voice():
    print("=== Testing /voice/process ===")
    wav_data = create_minimal_wav()
    
    files = {"file": ("test.wav", wav_data, "audio/wav")}
    data = {"preferred_language": "en"}
    
    try:
        resp = requests.post(f"{BASE_URL}/voice/process", files=files, data=data, timeout=30)
        print(f"Status: {resp.status_code}")
        try:
            print(f"Response: {resp.json()}")
        except:
            print(f"Response text: {resp.text[:500]}")
    except Exception as e:
        print(f"Request error: {e}")

if __name__ == "__main__":
    test_voice()
