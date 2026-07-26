# RCR s2t — Technical & Operational Documentation
**Rain's Computer Resurrection (RCR) Internal Tooling**

---

## 1. Project Overview
**RCR s2t** is a lightweight, local-first speech-to-text utility designed for low-spec and dark-themed desktop environments. Built using Python, Tkinter, and the Vosk Kaldi engine, it provides zero-latency offline transcription without relying on cloud APIs, external network calls, or proprietary keys.

---

## 2. Core Architecture

### Audio Pipeline
* **Backend:** PyAudio (`portaudio` binding)
* **Sampling Rate:** 16,000 Hz (16kHz), 16-bit Mono PCM (`paInt16`)
* **Visual Metering:** Calculates RMS (Root Mean Square) dynamically across 1024-byte audio chunks during recording buffers.

### Inference Engine
* **Model:** Vosk Light English Model (`vosk-model-small-en-us-0.15`)
* **Engine Type:** Offline Kaldi C-API wrapper (`vosk.KaldiRecognizer`)
* **Processing:** Asynchronous thread execution to prevent UI freezing during transcription calls.

---

## 3. Directory Layout

```text
speech2text/
├── app.py                   # Main Application Entry Point & GUI
├── model/                   # Local Vosk Speech Model Data
│   ├── am/                  # Acoustic Model
│   ├── graph/               # HCLG Graph
│   └── ivector/             # Feature Extractor Config
├── venv/                    # Python Virtual Environment
├── requirements.txt         # Package Dependencies
├── README.md                # General User Guide
└── RCR_DOCUMENTATION.md     # Technical Specification
