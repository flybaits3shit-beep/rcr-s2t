import speech_recognition as sr

def listen_and_transcribe():
    recognizer = sr.Recognizer()

    # Use the default system microphone
    with sr.Microphone() as source:
        print("Adjusting for background noise... (1 sec)")
        recognizer.adjust_for_ambient_noise(source, duration=1)

        print("Listening! Say something...")
        try:
            # Captures audio; times out if silent for 5s, stops a phrase after 10s
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=10)
            print("Transcribing...")

            # Uses Google's free web API recognizer
            text = recognizer.recognize_google(audio)
            print(f"\nTranscribed Text:\n> {text}\n")
            return text

        except sr.WaitTimeoutError:
            print("Error: No speech detected before timeout.")
        except sr.UnknownValueError:
            print("Error: Audio heard, but speech couldn't be understood.")
        except sr.RequestError as e:
            print(f"Error connecting to recognition service: {e}")

if __name__ == "__main__":
    listen_and_transcribe()
