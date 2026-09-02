import json
import sys
import pyaudio
from vosk import KaldiRecognizer, Model, SetLogLevel
 
#Tells Vosk to print minimal/no log messages.
SetLogLevel(0)
 
 
def load_recognizer(sample_rate: int = 16000) -> KaldiRecognizer:
    model = Model(lang="en-us")
    return KaldiRecognizer(model, sample_rate)
 
 
def start_microphone(sample_rate: int = 16000):
    p = pyaudio.PyAudio()
    stream = p.open(
        format=pyaudio.paInt16,
        channels=1,
        rate=sample_rate,
        input=True,
        frames_per_buffer=8000,
    )
    stream.start_stream()
    return p, stream
 
 
def listen_and_record(stream, recognizer: KaldiRecognizer) -> str:
    recorded_lines = []
    recording_enabled = False
    print('Listening... say "start" to begin, "stop" to finish.\n')
    try:
        while True:
            data = stream.read(4000, exception_on_overflow=False)
            if recognizer.AcceptWaveform(data):
                result = json.loads(recognizer.Result())
                text = result.get("text", "").strip()
                if not text:
                    continue
                print(f"  Recognised: {text}")
                if "start" in text.lower():
                    recording_enabled = True
                    print("  Recording ENABLED\n")
                    continue
                if "stop" in text.lower():
                    recording_enabled = False
                    print("  Recording STOPPED\n")
                    return " ".join(recorded_lines)
                if recording_enabled:
                    cleaned = text.lower().replace("start","").replace("stop","").strip()
                    if cleaned:
                        recorded_lines.append(cleaned)
                        print(f"  Captured: {cleaned}")
            else:
                partial = json.loads(recognizer.PartialResult()).get("partial","")
                if partial and not recording_enabled:
                    print(f"  ... {partial}", end="\r")
    except KeyboardInterrupt:
        return " ".join(recorded_lines)
 
 
def record_speech_once() -> str:
    recognizer = load_recognizer()
    p, stream = start_microphone()
    try:
        text = listen_and_record(stream, recognizer)
    finally:
        stream.stop_stream()
        stream.close()
        p.terminate()
    return text
 
 
if __name__ == "__main__":
    final = record_speech_once()
    print(f"\nFinal transcript:\n  {final}")
