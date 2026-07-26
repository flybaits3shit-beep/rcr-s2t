import os
import sys
import math
import struct
import wave
import io
import threading
import json
import tkinter as tk
from tkinter import ttk, messagebox
import pyaudio

try:
    import vosk
except ImportError:
    print("Vosk not installed. Run: pip install vosk")
    sys.exit(1)

# Neon Anarchy V2 Color Palette
COLOR_WIN_BG = "#23232A"       
COLOR_VIEW_BG = "#18181C"      
COLOR_BTN_BG = "#282830"       
COLOR_FG_NORM = "#DCDCE6"      
COLOR_FG_MUTED = "#6e6e78"     
COLOR_NEON_GREEN = "#00FF7F"   
COLOR_NEON_PURPLE = "#BF00FF"  
COLOR_NEON_PINK = "#FF00FF"    
COLOR_NEON_RED = "#FF0064"     

# Audio Specs
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 16000
CHUNK = 1024

MODEL_PATH = os.path.expanduser("~/Documents/speech2text/model")

class ManualRecorder:
    def __init__(self, level_callback):
        self.p = pyaudio.PyAudio()
        self.stream = None
        self.is_recording = False
        self.frames = []
        self.level_callback = level_callback
        self.thread = None

    def start_recording(self, error_cb):
        self.frames = []
        self.is_recording = True
        self.thread = threading.Thread(target=self._record_loop, args=(error_cb,), daemon=True)
        self.thread.start()

    def stop_recording(self):
        self.is_recording = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=1.5)
        self.level_callback(0.0)
        return b"".join(self.frames)

    def _record_loop(self, error_cb):
        try:
            self.stream = self.p.open(
                format=FORMAT,
                channels=CHANNELS,
                rate=RATE,
                input=True,
                frames_per_buffer=CHUNK
            )
        except Exception as e:
            error_cb(f"Mic error: {e}")
            self.is_recording = False
            return

        while self.is_recording:
            try:
                data = self.stream.read(CHUNK, exception_on_overflow=False)
                self.frames.append(data)

                # Calculate RMS for visual meter
                count = len(data) // 2
                shorts = struct.unpack(f"%dh" % count, data)
                sum_squares = sum(s**2 for s in shorts)
                rms = math.sqrt(sum_squares / count) if count > 0 else 0
                self.level_callback(min(1.0, rms / 2000.0))
            except IOError:
                continue

        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
            self.stream = None

class SpeechToTextApp:
    def __init__(self, root):
        self.root = root
        self.root.title("RCR s2t")
        self.root.geometry("640x580")
        self.root.minsize(500, 400)
        self.root.configure(bg=COLOR_WIN_BG)

        self.recorder = None
        self.audio_level = 0.0

        # Load Vosk Model
        self.status_var = tk.StringVar(value="Status: Loading Model...")
        self.root.after(100, self._init_vosk_model)

        # 1. Header Frame (TOP)
        header = tk.Frame(self.root, bg=COLOR_WIN_BG, padx=12, pady=10)
        header.pack(side=tk.TOP, fill=tk.X)
        
        title = tk.Label(
            header, 
            text="🎙️ RCR S2T", 
            font=("Sans", 13, "bold"), 
            bg=COLOR_WIN_BG, 
            fg=COLOR_NEON_GREEN
        )
        title.pack(side=tk.LEFT)

        self.status_label = tk.Label(
            header, 
            textvariable=self.status_var, 
            font=("Sans", 10, "italic"), 
            bg=COLOR_WIN_BG, 
            fg=COLOR_NEON_PURPLE
        )
        self.status_label.pack(side=tk.RIGHT)

        # 2. Audio Level Meter (TOP)
        meter_frame = tk.Frame(self.root, bg=COLOR_WIN_BG, padx=12, pady=2)
        meter_frame.pack(side=tk.TOP, fill=tk.X)
        
        meter_label = tk.Label(meter_frame, text="MIC LEVEL", font=("Sans", 8, "bold"), bg=COLOR_WIN_BG, fg=COLOR_FG_MUTED)
        meter_label.pack(anchor="w")

        self.meter_canvas = tk.Canvas(meter_frame, height=12, bg=COLOR_VIEW_BG, highlightthickness=1, highlightbackground=COLOR_BTN_BG)
        self.meter_canvas.pack(fill=tk.X, pady=(2, 6))
        self.meter_bar = self.meter_canvas.create_rectangle(0, 0, 0, 12, fill=COLOR_NEON_GREEN, width=0)

        # 3. Controls Panel (BOTTOM)
        controls = tk.Frame(self.root, bg=COLOR_WIN_BG, padx=12, pady=12)
        controls.pack(side=tk.BOTTOM, fill=tk.X)

        self.record_btn = tk.Button(
            controls, 
            text="🔴 RECORD", 
            font=("Sans", 10, "bold"),
            bg=COLOR_BTN_BG, 
            fg=COLOR_NEON_RED,
            activebackground=COLOR_NEON_RED,
            activeforeground="#FFFFFF",
            relief=tk.FLAT,
            bd=0,
            command=self.toggle_record,
            padx=14, 
            pady=6,
            state=tk.DISABLED
        )
        self.record_btn.pack(side=tk.LEFT, padx=(0, 5))

        clear_btn = tk.Button(
            controls, 
            text="Clear", 
            font=("Sans", 10),
            bg=COLOR_BTN_BG,
            fg=COLOR_FG_NORM,
            activebackground=COLOR_NEON_PINK,
            activeforeground="#FFFFFF",
            relief=tk.FLAT,
            bd=0,
            command=self.clear_text,
            padx=12, 
            pady=6
        )
        clear_btn.pack(side=tk.LEFT, padx=5)

        copy_btn = tk.Button(
            controls, 
            text="Copy Text", 
            font=("Sans", 10),
            bg=COLOR_BTN_BG,
            fg=COLOR_FG_NORM,
            activebackground=COLOR_NEON_PURPLE,
            activeforeground="#FFFFFF",
            relief=tk.FLAT,
            bd=0,
            command=self.copy_text,
            padx=12, 
            pady=6
        )
        copy_btn.pack(side=tk.RIGHT, padx=(5, 0))

        # 4. Text Output Area Frame (MIDDLE)
        text_frame = tk.Frame(self.root, bg=COLOR_WIN_BG, padx=12, pady=5)
        text_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        self.text_area = tk.Text(
            text_frame, 
            wrap=tk.WORD, 
            font=("Monospace", 11),
            bg=COLOR_VIEW_BG, 
            fg=COLOR_FG_NORM,
            insertbackground=COLOR_NEON_GREEN,
            selectbackground=COLOR_NEON_PURPLE,
            selectforeground="#FFFFFF",
            relief=tk.FLAT,
            bd=2,
            padx=12,
            pady=12
        )
        self.text_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(text_frame, command=self.text_area.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.text_area.config(yscrollcommand=scrollbar.set)

        self.vosk_model = None
        self.update_meter_gui()

    def _init_vosk_model(self):
        def load():
            if not os.path.exists(MODEL_PATH):
                self.root.after(0, lambda: self.status_var.set("Status: Model folder missing!"))
                return
            try:
                vosk.SetLogLevel(-1)
                self.vosk_model = vosk.Model(MODEL_PATH)
                self.root.after(0, lambda: self.status_var.set("Status: Ready (Offline)"))
                self.root.after(0, lambda: self.record_btn.config(state=tk.NORMAL))
            except Exception as e:
                self.root.after(0, lambda: self.status_var.set(f"Status: Model error ({e})"))

        threading.Thread(target=load, daemon=True).start()

    def update_meter_gui(self):
        canvas_width = self.meter_canvas.winfo_width()
        if canvas_width > 1:
            target_x = int(canvas_width * self.audio_level)
            self.meter_canvas.coords(self.meter_bar, 0, 0, target_x, 12)
            
            if self.audio_level > 0.7:
                self.meter_canvas.itemconfig(self.meter_bar, fill=COLOR_NEON_RED)
            elif self.audio_level > 0.4:
                self.meter_canvas.itemconfig(self.meter_bar, fill=COLOR_NEON_PINK)
            else:
                self.meter_canvas.itemconfig(self.meter_bar, fill=COLOR_NEON_GREEN)
                
        self.root.after(30, self.update_meter_gui)

    def set_audio_level(self, level):
        self.audio_level = level

    def toggle_record(self):
        if self.recorder is None or not self.recorder.is_recording:
            # Start Recording
            self.recorder = ManualRecorder(self.set_audio_level)
            self.recorder.start_recording(self.on_mic_error)
            
            self.record_btn.config(
                text="⏹ STOP & TRANSCRIBE", 
                fg="#FFFFFF",
                bg=COLOR_NEON_RED,
                activebackground=COLOR_NEON_RED,
                activeforeground="#FFFFFF"
            )
            self.status_var.set("Status: Recording...")
        else:
            # Stop Recording & Process
            self.status_var.set("Status: Transcribing...")
            self.record_btn.config(state=tk.DISABLED)
            
            threading.Thread(target=self._process_audio, daemon=True).start()

    def _process_audio(self):
        raw_pcm = self.recorder.stop_recording()
        self.recorder = None

        if not raw_pcm or len(raw_pcm) < 3200: # Less than ~0.1 sec
            self.root.after(0, lambda: self.status_var.set("Status: Audio too short"))
            self.root.after(0, self._reset_record_btn)
            return

        try:
            rec = vosk.KaldiRecognizer(self.vosk_model, RATE)
            rec.AcceptWaveform(raw_pcm)
            result = json.loads(rec.FinalResult())
            transcript = result.get("text", "").strip()

            if transcript:
                self.root.after(0, self.append_text, transcript + "\n\n")
                self.root.after(0, lambda: self.status_var.set("Status: Transcribed!"))
            else:
                self.root.after(0, lambda: self.status_var.set("Status: Could not understand audio"))
        except Exception as e:
            self.root.after(0, lambda: self.status_var.set(f"Status: Local Engine Error ({e})"))

        self.root.after(0, self._reset_record_btn)

    def _reset_record_btn(self):
        self.record_btn.config(
            state=tk.NORMAL,
            text="🔴 RECORD", 
            fg=COLOR_NEON_RED,
            bg=COLOR_BTN_BG,
            activebackground=COLOR_NEON_RED,
            activeforeground="#FFFFFF"
        )

    def on_mic_error(self, err_msg):
        self.root.after(0, lambda: self.status_var.set(f"Status: {err_msg}"))
        self.root.after(0, self._reset_record_btn)

    def append_text(self, text):
        self.text_area.insert(tk.END, text)
        self.text_area.see(tk.END)

    def clear_text(self):
        self.text_area.delete("1.0", tk.END)

    def copy_text(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(self.text_area.get("1.0", tk.END).strip())
        self.status_var.set("Status: Text copied!")

if __name__ == "__main__":
    root = tk.Tk()
    app = SpeechToTextApp(root)
    root.mainloop()
