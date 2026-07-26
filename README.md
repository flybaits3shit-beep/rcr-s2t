# RCR s2t (Speech To Text)

A lightweight, local-first speech-to-text GUI utility built for Rain's Computer Resurrection (RCR) environments.

## Features
* **100% Offline & Private:** Uses the Vosk Kaldi speech recognition engine—no API keys or internet connection required.
* **On-Demand Manual Recording:** Push-to-record controls eliminate unwanted background mic listening and API quota usage.
* **Real-time Audio Meter:** Visual gain level feedback to ensure mic input is capturing cleanly.
* **Neon Anarchy Theme:** Styled with native Tkinter components to fit dark neon desktop environments.

## Directory Structure
```text
~/Documents/speech2text/
├── app.py              # Main Python/Tkinter application
├── model/              # Vosk offline English model directory
├── venv/               # Local Python virtual environment
└── README.md           # Project documentation
