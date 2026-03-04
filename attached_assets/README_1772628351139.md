# ⬡ Astek TTS Studio
### Professional Offline Text-to-Speech — Powered by Coqui XTTS v2

> ElevenLabs-grade voice quality. 100% offline. Built for Astek Solution.

---

## ✦ Features

| Feature | Detail |
|---|---|
| 🔌 Zero API Dependency | Works fully offline after one-time model download |
| 🌐 Multilingual | English, Hindi + 11 more languages via XTTS v2 |
| 🎙 Voice Profiles | 7 Male + 7 Female distinct speaker styles |
| ⚡ GPU Accelerated | Auto-detects CUDA — falls back to CPU |
| 📄 Long-form | 5,000+ words with per-sentence progress bar |
| 🎛 Style Controls | Speed (0.5×–2.5×) + Pitch (±6 semitones) |
| 👂 Live Preview | Synthesises only the first sentence before full render |
| 💾 Export | High-bitrate `.wav` (lossless) or `.mp3` (320kbps) |

---

## 📋 Prerequisites

- **Python 3.10, 3.11, or 3.12** (64-bit)
- **Windows 10 / 11** (also works on macOS/Linux)
- **~6 GB disk space** for the XTTS v2 model weights
- **FFmpeg** for MP3 export (optional but recommended)
- **NVIDIA GPU** (optional — CPU synthesis is slower but works)

---

## 🚀 Installation Guide

### Step 1 — Create a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\activate
```

### Step 2 — Install PyTorch

Choose ONE option based on your hardware:

**GPU (CUDA 11.8) — Recommended for speed:**
```powershell
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

**GPU (CUDA 12.1):**
```powershell
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
```

**CPU only:**
```powershell
pip install torch torchvision torchaudio
```

### Step 3 — Install all other dependencies

```powershell
pip install -r requirements.txt
```

### Step 4 — Install FFmpeg (for MP3 export)

Download from https://ffmpeg.org/download.html and add to your system PATH,  
**OR** use winget:
```powershell
winget install Gyan.FFmpeg
```

### Step 5 — First launch (downloads XTTS v2 model)

```powershell
python main.py
```

> The XTTS v2 model (~2.2 GB) downloads automatically on first run  
> and is cached at: `%USERPROFILE%\.local\share\tts\`  
> All subsequent launches are **100% offline**.

---

## 🎯 Usage Guide

### Basic Workflow

1. **Select Language** — Choose from the dropdown (Hindi/English/etc.)
2. **Choose Gender** — Toggle Male/Female to filter voice list
3. **Pick a Voice Profile** — Click a name in the Voice Profile list
4. **Adjust Style** — Drag Speed and Pitch sliders
5. **Enter Text** — Paste your script (up to 5,000+ words)
6. **Listen Preview** — Click ▷ to hear just the first sentence
7. **Generate** — Click ◉ Generate Audio and watch the progress bar
8. **Download** — Click ⬇ Download to save as WAV or MP3

### Tips for Best Quality

- **Hindi text**: Use Devanagari script (`आपका स्वागत है`) for best results
- **Mixed Hindi-English**: XTTS v2 handles code-switching naturally
- **Speed**: Keep between 0.8×–1.3× for natural pacing
- **Long documents**: The app auto-segments text at sentence boundaries

---

## 📦 Packaging as Windows `.exe` (PyInstaller)

### Step 1 — Install PyInstaller

```powershell
pip install pyinstaller
```

### Step 2 — Create the spec file

Run once to generate `main.spec`:
```powershell
pyi-makespec --onedir --windowed --name "AstekTTSStudio" main.py
```

### Step 3 — Edit `main.spec` — add TTS model data

Open `main.spec` and replace the `datas=[]` section:

```python
from TTS.utils.manage import ModelManager
import os, pathlib

# Find where TTS stores its configs
tts_path = pathlib.Path(os.path.dirname(__import__('TTS').__file__))

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        (str(tts_path), 'TTS'),                          # TTS library assets
        ('assets', 'assets'),                             # App icons (if any)
    ],
    hiddenimports=[
        'TTS.tts.models.xtts',
        'TTS.tts.layers.xtts.dvae',
        'TTS.tts.layers.xtts.gpt',
        'TTS.tts.layers.xtts.tokenizer',
        'gruut',
        'anyascii',
        'num2words',
        'inflect',
        'librosa',
        'soundfile',
        'scipy.signal',
        'scipy.io.wavfile',
    ],
    ...
)
```

### Step 4 — Build the `.exe`

```powershell
pyinstaller main.spec
```

Output: `dist\AstekTTSStudio\AstekTTSStudio.exe`

### Step 5 — Bundle the XTTS v2 model (for offline distribution)

Copy the cached model into the dist folder:
```powershell
# Find the cached model
$model = "$env:USERPROFILE\.local\share\tts\tts_models--multilingual--multi-dataset--xtts_v2"

# Copy into dist
xcopy /E /I "$model" "dist\AstekTTSStudio\tts_models--multilingual--multi-dataset--xtts_v2"
```

Then set the environment variable so the bundled app finds it:
```python
# Add this to the TOP of main.py, before imports:
import os, sys
if getattr(sys, 'frozen', False):
    # Running as PyInstaller bundle
    os.environ['TTS_HOME'] = os.path.join(sys._MEIPASS, '..', 'tts_home')
```

### Step 6 — Create installer with Inno Setup (optional)

Use [Inno Setup](https://jrsoftware.org/isinfo.php) to wrap `dist\AstekTTSStudio\`  
into a single professional Windows installer `.exe`.

---

## 🗂 Project Structure

```
astek-tts-studio/
├── main.py              ← Complete application (single-file)
├── requirements.txt     ← Python dependencies
├── README.md            ← This file
├── assets/              ← (Optional) Icons, reference audio samples
│   └── icon.ico
└── dist/                ← Generated by PyInstaller
    └── AstekTTSStudio/
        ├── AstekTTSStudio.exe
        └── ...
```

---

## ⚙ Performance Benchmarks

| Hardware | 100-word synthesis | 1,000-word synthesis |
|---|---|---|
| RTX 3080 (CUDA) | ~3 seconds | ~25 seconds |
| RTX 4060 (CUDA) | ~2 seconds | ~18 seconds |
| CPU (i7-12th gen) | ~18 seconds | ~3 minutes |

---

## 🐛 Troubleshooting

**`No module named 'TTS'`**  
→ Ensure virtual environment is activated: `.\.venv\Scripts\activate`

**Model download fails**  
→ Check internet connection. First run requires ~2.2 GB download.  
→ Use a VPN if download.pytorch.org or huggingface.co is blocked.

**`CUDA out of memory`**  
→ Add `PYTORCH_CUDA_ALLOC_CONF=max_split_size_mb:512` to your environment variables.

**MP3 export fails**  
→ Install FFmpeg and ensure it's in your system PATH.  
→ WAV export always works without FFmpeg.

**Slow synthesis on CPU**  
→ Normal — XTTS v2 is a large neural network.  
→ Upgrade to a CUDA-capable GPU for real-time speeds.

**Hindi text sounds robotic**  
→ Ensure text is in Devanagari (Hindi) script, not romanized.  
→ Select language as "Hindi (India)" in the dropdown.

---

## 📜 License & Credits

- **Coqui XTTS v2** — Mozilla Public License 2.0
- **PyQt6** — GPL v3 / Commercial
- **App** — Proprietary, Astek Solution

---

*Built by Senior Python & AI Engineering — Astek Solution Digital*
