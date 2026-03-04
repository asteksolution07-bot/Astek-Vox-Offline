"""
═══════════════════════════════════════════════════════════════════════
  ASTEK SOLUTION — OFFLINE TTS STUDIO
  ElevenLabs-Grade Text-to-Speech | Powered by Coqui XTTS v2
  Senior Python & AI Engineer Build — Single-File Architecture
═══════════════════════════════════════════════════════════════════════
"""

import sys
import os

# ── PyInstaller Support ─────────────────────────────────────────────
if getattr(sys, 'frozen', False):
    # Running as PyInstaller bundle
    os.environ['TTS_HOME'] = os.path.join(sys._MEIPASS, '..', 'tts_home')

import re
import time
import tempfile
import threading
from pathlib import Path
from typing import Optional, List

# ── PyQt6 ────────────────────────────────────────────────────────────
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QTextEdit, QPushButton, QComboBox, QSlider, QProgressBar,
    QFileDialog, QFrame, QSplitter, QScrollArea, QSizePolicy,
    QStatusBar, QMessageBox, QSpacerItem, QGroupBox, QSpinBox,
    QListWidget, QListWidgetItem, QStackedWidget, QLineEdit
)
from PyQt6.QtCore import (
    Qt, QThread, pyqtSignal, QTimer, QSize, QPropertyAnimation,
    QEasingCurve, QRect, pyqtProperty
)
from PyQt6.QtGui import (
    QFont, QFontDatabase, QPalette, QColor, QIcon, QPixmap,
    QPainter, QBrush, QLinearGradient, QPen, QTextCharFormat,
    QSyntaxHighlighter, QTextDocument
)

# ── Audio ─────────────────────────────────────────────────────────────
import numpy as np
import soundfile as sf

try:
    from pydub import AudioSegment
    PYDUB_AVAILABLE = True
except ImportError:
    PYDUB_AVAILABLE = False

# ── TTS (lazy import — loaded in worker thread) ───────────────────────
TTS_MODULE = None

# ═══════════════════════════════════════════════════════════════════════
#  CONSTANTS & VOICE PROFILES
# ═══════════════════════════════════════════════════════════════════════

APP_NAME    = "Astek TTS Studio"
APP_VERSION = "2.0.0"
MODEL_NAME  = "tts_models/multilingual/multi-dataset/xtts_v2"

# XTTS v2 built-in speaker names (subset — full list loaded at runtime)
VOICE_PROFILES = {
    "Male": [
        {"name": "Ethan (Deep)",        "speaker": "Viktor Eka"},
        {"name": "Arjun (Warm Hindi)",  "speaker": "Suad Qasim"},
        {"name": "Marcus (Broadcast)",  "speaker": "Damien Black"},
        {"name": "James (Authoritative)","speaker": "Aaron Dreschner"},
        {"name": "Carlos (Smooth)",     "speaker": "Baldur Sanjin"},
        {"name": "Raj (Conversational)","speaker": "Craig Gutsy"},
        {"name": "Leo (Young & Clear)", "speaker": "Dionisio Schuyler"},
    ],
    "Female": [
        {"name": "Priya (Natural)",     "speaker": "Daisy Studious"},
        {"name": "Sophie (Professional)","speaker": "Gracie Wise"},
        {"name": "Aria (Expressive)",   "speaker": "Alison Dietlinde"},
        {"name": "Maya (Warm)",         "speaker": "Ana Florence"},
        {"name": "Zara (Studio)",       "speaker": "Annmarie Nele"},
        {"name": "Kavya (Hindi-Hindi)", "speaker": "Brenda Stern"},
        {"name": "Luna (Narrator)",     "speaker": "Chandra MacFarland"},
    ],
}

LANGUAGES = {
    "English (US)":  "en",
    "Hindi (India)": "hi",
    "Spanish":       "es",
    "French":        "fr",
    "German":        "de",
    "Italian":       "it",
    "Portuguese":    "pt",
    "Polish":        "pl",
    "Turkish":       "tr",
    "Russian":       "ru",
    "Japanese":      "ja",
    "Korean":        "ko",
    "Chinese":       "zh-cn",
}

SAMPLE_SENTENCES = {
    "en": "Welcome to Astek TTS Studio. This is a preview of the selected voice profile.",
    "hi": "आस्टेक टीटीएस स्टूडियो में आपका स्वागत है। यह चयनित आवाज़ प्रोफ़ाइल का पूर्वावलोकन है।",
}

# Branding colors for Astek Solution (Obsidian Pro Dark Theme)
PALETTE = {
    "bg_primary":    "#0D0F14",   # near-black
    "bg_secondary":  "#13161E",   # sidebar / panels
    "bg_tertiary":   "#1A1E2A",   # cards
    "bg_elevated":   "#1F2435",   # inputs
    "border":        "#252A3A",   # dividers
    "border_active": "#3D4462",   # focused borders
    "accent":        "#5B6EF5",   # Astek blue-violet
    "accent_dim":    "#3D4FBF",   # hover accent
    "accent_glow":   "rgba(91,110,245,0.15)",
    "success":       "#2ECC71",
    "warning":       "#F39C12",
    "error":         "#E74C3C",
    "text_primary":  "#E8EAFF",   # main text
    "text_secondary":"#8B91B3",   # muted
    "text_dim":      "#4A5070",   # very muted
    "white":         "#FFFFFF",
}

def px(color_key: str) -> str:
    """Return palette color by key."""
    return PALETTE.get(color_key, "#FFFFFF")

# ═══════════════════════════════════════════════════════════════════════
#  STYLESHEET
# ═══════════════════════════════════════════════════════════════════════

GLOBAL_QSS = f"""
/* ── Global ──────────────────────────────────────────── */
* {{
    font-family: 'Segoe UI', 'SF Pro Display', 'Ubuntu', sans-serif;
    color: {px('text_primary')};
    outline: none;
}}
QMainWindow, QWidget {{
    background-color: {px('bg_primary')};
}}

/* ── Scrollbars ──────────────────────────────────────── */
QScrollBar:vertical {{
    background: {px('bg_secondary')};
    width: 8px;
    border-radius: 4px;
}}
QScrollBar::handle:vertical {{
    background: {px('border_active')};
    border-radius: 4px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{
    background: {px('accent')};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}

/* ── QTextEdit ───────────────────────────────────────── */
QTextEdit {{
    background-color: {px('bg_elevated')};
    border: 1.5px solid {px('border')};
    border-radius: 10px;
    padding: 16px;
    font-size: 14px;
    line-height: 1.7;
    selection-background-color: {px('accent_dim')};
}}
QTextEdit:focus {{
    border-color: {px('accent')};
    background-color: {px('bg_elevated')};
}}

/* ── QComboBox ───────────────────────────────────────── */
QComboBox {{
    background-color: {px('bg_elevated')};
    border: 1.5px solid {px('border')};
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 13px;
    min-height: 36px;
}}
QComboBox:hover {{
    border-color: {px('border_active')};
}}
QComboBox:focus {{
    border-color: {px('accent')};
}}
QComboBox::drop-down {{
    border: none;
    width: 30px;
}}
QComboBox::down-arrow {{
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid {px('text_secondary')};
    margin-right: 8px;
}}
QComboBox QAbstractItemView {{
    background-color: {px('bg_tertiary')};
    border: 1.5px solid {px('border_active')};
    border-radius: 8px;
    padding: 4px;
    selection-background-color: {px('accent_dim')};
}}

/* ── QSlider ─────────────────────────────────────────── */
QSlider::groove:horizontal {{
    height: 4px;
    background: {px('border')};
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    background: {px('accent')};
    width: 16px;
    height: 16px;
    border-radius: 8px;
    margin: -6px 0;
    border: 2px solid {px('bg_primary')};
}}
QSlider::handle:horizontal:hover {{
    background: {px('white')};
    border-color: {px('accent')};
}}
QSlider::sub-page:horizontal {{
    background: {px('accent')};
    border-radius: 2px;
}}

/* ── QProgressBar ────────────────────────────────────── */
QProgressBar {{
    background-color: {px('bg_elevated')};
    border: none;
    border-radius: 6px;
    height: 8px;
    text-align: center;
    font-size: 11px;
    color: {px('text_secondary')};
}}
QProgressBar::chunk {{
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 {px('accent_dim')},
        stop:1 {px('accent')}
    );
    border-radius: 6px;
}}

/* ── QListWidget ─────────────────────────────────────── */
QListWidget {{
    background-color: {px('bg_elevated')};
    border: 1.5px solid {px('border')};
    border-radius: 8px;
    padding: 4px;
    font-size: 13px;
}}
QListWidget::item {{
    padding: 8px 10px;
    border-radius: 6px;
    margin: 1px 0;
}}
QListWidget::item:hover {{
    background-color: {px('bg_tertiary')};
}}
QListWidget::item:selected {{
    background-color: {px('accent_dim')};
    color: {px('white')};
}}

/* ── QGroupBox ───────────────────────────────────────── */
QGroupBox {{
    border: 1.5px solid {px('border')};
    border-radius: 10px;
    margin-top: 14px;
    padding-top: 10px;
    font-size: 11px;
    font-weight: 600;
    color: {px('text_dim')};
    letter-spacing: 1.2px;
    text-transform: uppercase;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 8px;
    background-color: {px('bg_primary')};
}}

/* ── QLabel ──────────────────────────────────────────── */
QLabel {{
    background: transparent;
}}

/* ── QStatusBar ──────────────────────────────────────── */
QStatusBar {{
    background-color: {px('bg_secondary')};
    border-top: 1px solid {px('border')};
    font-size: 12px;
    padding: 4px 12px;
    color: {px('text_secondary')};
}}

/* ── QSplitter ───────────────────────────────────────── */
QSplitter::handle {{
    background-color: {px('border')};
    width: 1px;
}}

/* ── QFrame ──────────────────────────────────────────── */
QFrame[frameShape="4"],
QFrame[frameShape="5"] {{
    color: {px('border')};
}}
"""

# ═══════════════════════════════════════════════════════════════════════
#  CUSTOM BUTTON WIDGETS
# ═══════════════════════════════════════════════════════════════════════

class PrimaryButton(QPushButton):
    """Gradient accent button with hover glow."""
    def __init__(self, text: str, icon_char: str = "", parent=None):
        label = f"{icon_char}  {text}" if icon_char else text
        super().__init__(label, parent)
        self.setMinimumHeight(42)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._apply_style(False)

    def _apply_style(self, hovered: bool):
        bg = px('accent_dim') if hovered else px('accent')
        self.setStyleSheet(f"""
            QPushButton {{
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 {bg}, stop:1 {px('accent')}
                );
                color: {px('white')};
                border: none;
                border-radius: 8px;
                font-size: 13px;
                font-weight: 600;
                padding: 0 20px;
                letter-spacing: 0.3px;
            }}
            QPushButton:pressed {{
                background: {px('accent_dim')};
            }}
            QPushButton:disabled {{
                background: {px('border')};
                color: {px('text_dim')};
            }}
        """)

    def enterEvent(self, e):
        self._apply_style(True)
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._apply_style(False)
        super().leaveEvent(e)


class GhostButton(QPushButton):
    """Outlined ghost-style button."""
    def __init__(self, text: str, icon_char: str = "", parent=None):
        label = f"{icon_char}  {text}" if icon_char else text
        super().__init__(label, parent)
        self.setMinimumHeight(38)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                color: {px('text_secondary')};
                border: 1.5px solid {px('border_active')};
                border-radius: 8px;
                font-size: 12px;
                font-weight: 500;
                padding: 0 16px;
            }}
            QPushButton:hover {{
                color: {px('text_primary')};
                border-color: {px('accent')};
                background: {px('accent_glow')};
            }}
            QPushButton:pressed {{
                background: {px('accent_dim')};
            }}
            QPushButton:disabled {{
                color: {px('text_dim')};
                border-color: {px('border')};
            }}
        """)


class DangerButton(QPushButton):
    """Red stop/cancel button."""
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setMinimumHeight(38)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                color: {px('error')};
                border: 1.5px solid {px('error')};
                border-radius: 8px;
                font-size: 12px;
                font-weight: 600;
                padding: 0 16px;
            }}
            QPushButton:hover {{
                background: rgba(231,76,60,0.15);
            }}
            QPushButton:pressed {{
                background: rgba(231,76,60,0.3);
            }}
        """)

# ═══════════════════════════════════════════════════════════════════════
#  LABEL WITH BADGE
# ═══════════════════════════════════════════════════════════════════════

class SectionLabel(QLabel):
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setStyleSheet(f"""
            color: {px('text_dim')};
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 1.5px;
            text-transform: uppercase;
            padding-bottom: 4px;
        """)


class ValueLabel(QLabel):
    """Right-aligned live value display for sliders."""
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.setFixedWidth(42)
        self.setStyleSheet(f"""
            color: {px('accent')};
            font-size: 12px;
            font-weight: 700;
            background: {px('accent_glow')};
            border-radius: 5px;
            padding: 2px 6px;
        """)

# ═══════════════════════════════════════════════════════════════════════
#  WORD-COUNT BADGE
# ═══════════════════════════════════════════════════════════════════════

class WordCountLabel(QLabel):
    def __init__(self, parent=None):
        super().__init__("0 words", parent)
        self.setAlignment(Qt.AlignmentFlag.AlignRight)
        self._update_style(0)

    def update_count(self, text: str):
        count = len(text.split()) if text.strip() else 0
        self.setText(f"{count:,} words")
        self._update_style(count)

    def _update_style(self, count: int):
        color = px('success') if count <= 5000 else px('warning')
        self.setStyleSheet(f"""
            color: {color};
            font-size: 11px;
            font-weight: 600;
        """)

# ═══════════════════════════════════════════════════════════════════════
#  MODEL LOADER THREAD
# ═══════════════════════════════════════════════════════════════════════

class ModelLoaderThread(QThread):
    progress  = pyqtSignal(str)
    finished  = pyqtSignal(object)   # emits TTS instance or None
    error     = pyqtSignal(str)

    def run(self):
        try:
            self.progress.emit("Importing TTS library…")
            from TTS.api import TTS
            global TTS_MODULE
            TTS_MODULE = TTS

            self.progress.emit(f"Loading {MODEL_NAME}…")
            import torch
            gpu = torch.cuda.is_available()
            device = "cuda" if gpu else "cpu"
            self.progress.emit(f"Device: {'GPU ⚡' if gpu else 'CPU'} — loading model weights…")

            tts = TTS(MODEL_NAME, gpu=gpu)
            self.progress.emit("Model ready ✓")
            self.finished.emit(tts)

        except Exception as e:
            self.error.emit(str(e))
            self.finished.emit(None)

# ═══════════════════════════════════════════════════════════════════════
#  SYNTHESIS WORKER THREAD
# ═══════════════════════════════════════════════════════════════════════

class SynthesisWorker(QThread):
    """Handles chunked TTS synthesis with progress reporting."""

    progress_update  = pyqtSignal(int, int, str)   # current, total, msg
    segment_done     = pyqtSignal(str)              # temp wav path
    finished         = pyqtSignal(str)              # final wav path
    error            = pyqtSignal(str)

    def __init__(
        self,
        tts_instance,
        text: str,
        speaker: str,
        language: str,
        speed: float,
        pitch_semitones: int,
        preview_mode: bool = False,
    ):
        super().__init__()
        self.tts        = tts_instance
        self.text       = text
        self.speaker    = speaker
        self.language   = language
        self.speed      = speed
        self.pitch      = pitch_semitones
        self.preview    = preview_mode
        self._stop_flag = threading.Event()

    def stop(self):
        self._stop_flag.set()

    # ── Text splitter ────────────────────────────────────────────────
    @staticmethod
    def split_into_sentences(text: str) -> List[str]:
        """Split on sentence boundaries, max ~400 chars per chunk."""
        # Split on period/exclamation/question mark + whitespace
        raw = re.split(r'(?<=[।.!?])\s+', text.strip())
        chunks, current = [], ""
        for sentence in raw:
            if len(current) + len(sentence) < 400:
                current = (current + " " + sentence).strip()
            else:
                if current:
                    chunks.append(current)
                current = sentence
        if current:
            chunks.append(current)
        return [c for c in chunks if c.strip()]

    # ── Pitch shift (pydub) ──────────────────────────────────────────
    @staticmethod
    def shift_pitch(wav_path: str, semitones: int) -> str:
        if semitones == 0 or not PYDUB_AVAILABLE:
            return wav_path
        try:
            sound = AudioSegment.from_wav(wav_path)
            # Pitch shift by resampling
            new_sample_rate = int(sound.frame_rate * (2 ** (semitones / 12.0)))
            shifted = sound._spawn(
                sound.raw_data,
                overrides={"frame_rate": new_sample_rate}
            ).set_frame_rate(sound.frame_rate)
            shifted.export(wav_path, format="wav")
        except Exception:
            pass  # graceful degradation
        return wav_path

    def run(self):
        try:
            sentences = self.split_into_sentences(self.text)
            if self.preview:
                sentences = sentences[:1]   # only first sentence

            total    = len(sentences)
            tmp_dir  = tempfile.mkdtemp(prefix="astek_tts_")
            seg_paths = []

            for i, sentence in enumerate(sentences):
                if self._stop_flag.is_set():
                    self.error.emit("Synthesis cancelled.")
                    return

                self.progress_update.emit(i + 1, total, f"Synthesising segment {i+1}/{total}…")

                out_path = os.path.join(tmp_dir, f"seg_{i:04d}.wav")

                self.tts.tts_to_file(
                    text=sentence,
                    speaker=self.speaker,
                    language=self.language,
                    file_path=out_path,
                    speed=self.speed,
                )

                # Apply pitch shift
                self.shift_pitch(out_path, self.pitch)
                seg_paths.append(out_path)
                self.segment_done.emit(out_path)

            # ── Merge segments ────────────────────────────────────
            self.progress_update.emit(total, total, "Merging audio segments…")
            final_path = os.path.join(tmp_dir, "output_final.wav")

            if PYDUB_AVAILABLE:
                combined = AudioSegment.empty()
                silence  = AudioSegment.silent(duration=350)
                for p in seg_paths:
                    combined += AudioSegment.from_wav(p) + silence
                combined.export(final_path, format="wav")
            else:
                # numpy fallback
                arrays, rates = [], []
                for p in seg_paths:
                    data, sr = sf.read(p)
                    arrays.append(data)
                    rates.append(sr)
                # Pad/trim to same shape if needed
                sr = rates[0]
                # Add 0.35s silence between
                silence_samples = int(sr * 0.35)
                silence_arr = np.zeros((silence_samples,) + arrays[0].shape[1:], dtype=arrays[0].dtype)
                merged = []
                for arr in arrays:
                    merged.append(arr)
                    merged.append(silence_arr)
                final_audio = np.concatenate(merged, axis=0)
                sf.write(final_path, final_audio, sr)

            self.finished.emit(final_path)

        except Exception as e:
            self.error.emit(f"Synthesis error: {e}")

# ═══════════════════════════════════════════════════════════════════════
#  SIDEBAR WIDGET
# ═══════════════════════════════════════════════════════════════════════

class SidebarWidget(QWidget):
    voice_changed   = pyqtSignal()
    preview_clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(280)
        self.setStyleSheet(f"background-color: {px('bg_secondary')};")
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 20, 16, 20)
        layout.setSpacing(16)

        # ── Logo / Brand ─────────────────────────────────────────────
        logo_frame = QFrame()
        logo_frame.setStyleSheet(f"""
            background: qlineargradient(
                x1:0, y1:0, x2:1, y2:1,
                stop:0 {px('accent_dim')}, stop:1 {px('accent')}
            );
            border-radius: 12px;
        """)
        logo_layout = QVBoxLayout(logo_frame)
        logo_layout.setContentsMargins(16, 14, 16, 14)

        brand = QLabel("⬡  ASTEK")
        brand.setStyleSheet(f"""
            color: {px('white')};
            font-size: 17px;
            font-weight: 800;
            letter-spacing: 3px;
        """)
        sub = QLabel("TTS Studio")
        sub.setStyleSheet(f"""
            color: rgba(255,255,255,0.65);
            font-size: 11px;
            font-weight: 500;
            letter-spacing: 1px;
        """)
        logo_layout.addWidget(brand)
        logo_layout.addWidget(sub)
        layout.addWidget(logo_frame)

        # ── Language ─────────────────────────────────────────────────
        layout.addWidget(SectionLabel("Language"))
        self.lang_combo = QComboBox()
        for lang_name in LANGUAGES:
            self.lang_combo.addItem(lang_name)
        layout.addWidget(self.lang_combo)

        # ── Gender ───────────────────────────────────────────────────
        layout.addWidget(SectionLabel("Gender"))
        self.gender_combo = QComboBox()
        self.gender_combo.addItems(["Male", "Female"])
        self.gender_combo.currentTextChanged.connect(self._refresh_voices)
        layout.addWidget(self.gender_combo)

        # ── Voice Profile ────────────────────────────────────────────
        layout.addWidget(SectionLabel("Voice Profile"))
        self.voice_list = QListWidget()
        self.voice_list.setMaximumHeight(180)
        self._refresh_voices("Male")
        layout.addWidget(self.voice_list)

        # ── Preview button ────────────────────────────────────────────
        self.preview_btn = GhostButton("Listen Preview", "▷")
        self.preview_btn.clicked.connect(self.preview_clicked.emit)
        layout.addWidget(self.preview_btn)

        # ── Speed ────────────────────────────────────────────────────
        grp_style = QGroupBox("Voice Style")
        grp_style.setStyleSheet(f"""
            QGroupBox {{
                border: 1.5px solid {px('border')};
                border-radius: 10px;
                margin-top: 14px;
                padding-top: 10px;
                color: {px('text_dim')};
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 1.2px;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 6px;
                background: {px('bg_secondary')};
            }}
        """)
        grp_layout = QVBoxLayout(grp_style)
        grp_layout.setSpacing(10)
        grp_layout.setContentsMargins(12, 14, 12, 14)

        # Speed row
        speed_row = QHBoxLayout()
        speed_row.addWidget(SectionLabel("Speed"))
        self.speed_val = ValueLabel("1.0×")
        speed_row.addWidget(self.speed_val)
        grp_layout.addLayout(speed_row)

        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setRange(5, 25)    # 0.5 → 2.5 (×10)
        self.speed_slider.setValue(10)
        self.speed_slider.valueChanged.connect(self._speed_changed)
        grp_layout.addWidget(self.speed_slider)

        # Pitch row
        pitch_row = QHBoxLayout()
        pitch_row.addWidget(SectionLabel("Pitch"))
        self.pitch_val = ValueLabel("0 st")
        pitch_row.addWidget(self.pitch_val)
        grp_layout.addLayout(pitch_row)

        self.pitch_slider = QSlider(Qt.Orientation.Horizontal)
        self.pitch_slider.setRange(-6, 6)
        self.pitch_slider.setValue(0)
        self.pitch_slider.valueChanged.connect(self._pitch_changed)
        grp_layout.addWidget(self.pitch_slider)

        layout.addWidget(grp_style)
        layout.addStretch()

        # ── Model status badge ────────────────────────────────────────
        self.model_badge = QLabel("⏳  Loading model…")
        self.model_badge.setStyleSheet(f"""
            color: {px('warning')};
            font-size: 11px;
            font-weight: 600;
            padding: 8px 12px;
            background: rgba(243,156,18,0.1);
            border: 1px solid rgba(243,156,18,0.3);
            border-radius: 8px;
        """)
        self.model_badge.setWordWrap(True)
        layout.addWidget(self.model_badge)

    def _refresh_voices(self, gender: str):
        self.voice_list.clear()
        for profile in VOICE_PROFILES.get(gender, []):
            item = QListWidgetItem(profile["name"])
            item.setData(Qt.ItemDataRole.UserRole, profile["speaker"])
            self.voice_list.addItem(item)
        if self.voice_list.count():
            self.voice_list.setCurrentRow(0)

    def _speed_changed(self, val: int):
        speed = val / 10.0
        self.speed_val.setText(f"{speed:.1f}×")

    def _pitch_changed(self, val: int):
        sign = "+" if val > 0 else ""
        self.pitch_val.setText(f"{sign}{val} st")

    def set_model_ready(self, ready: bool):
        if ready:
            self.model_badge.setText("✓  XTTS v2 Ready — Offline")
            self.model_badge.setStyleSheet(f"""
                color: {px('success')};
                font-size: 11px;
                font-weight: 600;
                padding: 8px 12px;
                background: rgba(46,204,113,0.1);
                border: 1px solid rgba(46,204,113,0.3);
                border-radius: 8px;
            """)
        else:
            self.model_badge.setText("✗  Model unavailable")
            self.model_badge.setStyleSheet(f"""
                color: {px('error')};
                font-size: 11px;
                padding: 8px 12px;
                background: rgba(231,76,60,0.1);
                border: 1px solid rgba(231,76,60,0.3);
                border-radius: 8px;
            """)

    def set_model_loading(self, msg: str):
        self.model_badge.setText(f"⏳  {msg}")

    # ── Getters ──────────────────────────────────────────────────────
    @property
    def language_code(self) -> str:
        name = self.lang_combo.currentText()
        return LANGUAGES.get(name, "en")

    @property
    def speaker_name(self) -> str:
        item = self.voice_list.currentItem()
        if item:
            return item.data(Qt.ItemDataRole.UserRole)
        return "Daisy Studious"

    @property
    def speed(self) -> float:
        return self.speed_slider.value() / 10.0

    @property
    def pitch(self) -> int:
        return self.pitch_slider.value()

# ═══════════════════════════════════════════════════════════════════════
#  CENTRAL EDITOR WIDGET
# ═══════════════════════════════════════════════════════════════════════

class EditorWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 0)
        layout.setSpacing(12)

        # ── Header ───────────────────────────────────────────────────
        header = QHBoxLayout()
        title = QLabel("Text Input")
        title.setStyleSheet(f"""
            color: {px('text_primary')};
            font-size: 15px;
            font-weight: 700;
        """)
        self.word_count = WordCountLabel()
        header.addWidget(title)
        header.addStretch()
        header.addWidget(self.word_count)
        layout.addLayout(header)

        # ── Text Area ────────────────────────────────────────────────
        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText(
            "Paste or type your script here…\n\n"
            "✦  Supports English, Hindi, and 10+ languages\n"
            "✦  Up to 5,000+ words for long-form narration\n"
            "✦  Sentences are auto-segmented for smooth synthesis"
        )
        self.text_edit.textChanged.connect(self._on_text_changed)
        self.text_edit.setMinimumHeight(320)
        layout.addWidget(self.text_edit)

        # ── Progress section ─────────────────────────────────────────
        prog_frame = QFrame()
        prog_frame.setStyleSheet(f"""
            background: {px('bg_secondary')};
            border-radius: 10px;
        """)
        prog_layout = QVBoxLayout(prog_frame)
        prog_layout.setContentsMargins(14, 12, 14, 12)
        prog_layout.setSpacing(8)

        prog_header = QHBoxLayout()
        self.prog_label = QLabel("Ready")
        self.prog_label.setStyleSheet(f"color: {px('text_secondary')}; font-size: 12px;")
        self.prog_percent = QLabel("—")
        self.prog_percent.setStyleSheet(f"color: {px('accent')}; font-size: 12px; font-weight: 700;")
        prog_header.addWidget(self.prog_label)
        prog_header.addStretch()
        prog_header.addWidget(self.prog_percent)
        prog_layout.addLayout(prog_header)

        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(8)
        prog_layout.addWidget(self.progress_bar)

        layout.addWidget(prog_frame)

        # ── Action buttons ────────────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        self.generate_btn = PrimaryButton("Generate Audio", "◉")
        self.generate_btn.setMinimumWidth(180)

        self.stop_btn = DangerButton("✕  Stop")
        self.stop_btn.setEnabled(False)
        self.stop_btn.setFixedWidth(90)

        self.download_btn = GhostButton("Download", "⬇")
        self.download_btn.setMinimumWidth(140)
        self.download_btn.setEnabled(False)

        self.clear_btn = GhostButton("Clear", "✕")
        self.clear_btn.setFixedWidth(90)
        self.clear_btn.clicked.connect(self.text_edit.clear)

        btn_row.addWidget(self.generate_btn)
        btn_row.addWidget(self.stop_btn)
        btn_row.addStretch()
        btn_row.addWidget(self.clear_btn)
        btn_row.addWidget(self.download_btn)
        layout.addLayout(btn_row)

        layout.addSpacing(16)

    def _on_text_changed(self):
        self.word_count.update_count(self.text_edit.toPlainText())

    def set_progress(self, current: int, total: int, msg: str):
        pct = int((current / total) * 100) if total > 0 else 0
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(current)
        self.prog_label.setText(msg)
        self.prog_percent.setText(f"{pct}%")

    def reset_progress(self):
        self.progress_bar.setValue(0)
        self.prog_label.setText("Ready")
        self.prog_percent.setText("—")

    @property
    def text(self) -> str:
        return self.text_edit.toPlainText().strip()

# ═══════════════════════════════════════════════════════════════════════
#  MAIN WINDOW
# ═══════════════════════════════════════════════════════════════════════

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.tts_engine: Optional[object]         = None
        self.worker: Optional[SynthesisWorker]    = None
        self.loader: Optional[ModelLoaderThread]  = None
        self._last_output_path: Optional[str]     = None

        self._init_window()
        self._build_ui()
        self._load_model()

    # ── Window setup ─────────────────────────────────────────────────
    def _init_window(self):
        self.setWindowTitle(f"{APP_NAME}  v{APP_VERSION}")
        self.setMinimumSize(1100, 720)
        self.resize(1280, 800)
        self.setStyleSheet(GLOBAL_QSS)

    # ── UI construction ───────────────────────────────────────────────
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Sidebar
        self.sidebar = SidebarWidget()
        self.sidebar.preview_clicked.connect(self._run_preview)
        root.addWidget(self.sidebar)

        # Divider
        div = QFrame()
        div.setFrameShape(QFrame.Shape.VLine)
        div.setStyleSheet(f"color: {px('border')}; background: {px('border')}; max-width: 1px;")
        root.addWidget(div)

        # Main editor
        self.editor = EditorWidget()
        self.editor.generate_btn.clicked.connect(self._run_synthesis)
        self.editor.stop_btn.clicked.connect(self._stop_synthesis)
        self.editor.download_btn.clicked.connect(self._download)
        root.addWidget(self.editor, stretch=1)

        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self._status("Loading XTTS v2 model — please wait…", px('warning'))

    # ── Model loading ─────────────────────────────────────────────────
    def _load_model(self):
        self.loader = ModelLoaderThread()
        self.loader.progress.connect(self._on_loader_progress)
        self.loader.finished.connect(self._on_loader_finished)
        self.loader.error.connect(self._on_loader_error)
        self.loader.start()

    def _on_loader_progress(self, msg: str):
        self.sidebar.set_model_loading(msg)
        self._status(msg, px('warning'))

    def _on_loader_finished(self, tts):
        if tts is not None:
            self.tts_engine = tts
            self.sidebar.set_model_ready(True)
            self._status("✓  XTTS v2 ready — fully offline", px('success'))
            self.editor.generate_btn.setEnabled(True)
            self.sidebar.preview_btn.setEnabled(True)
        else:
            self.sidebar.set_model_ready(False)
            self._status("✗  Model failed to load — check console", px('error'))
            self.editor.generate_btn.setEnabled(False)

    def _on_loader_error(self, msg: str):
        self._status(f"Error: {msg}", px('error'))

    # ── Synthesis ─────────────────────────────────────────────────────
    def _run_synthesis(self, preview: bool = False):
        if not self.tts_engine:
            self._show_error("Model not ready", "XTTS v2 is still loading. Please wait.")
            return

        text = self.editor.text
        if not text:
            self._show_error("No text", "Please enter some text to synthesise.")
            return

        self.editor.generate_btn.setEnabled(False)
        self.editor.stop_btn.setEnabled(True)
        self.editor.download_btn.setEnabled(False)
        self.editor.reset_progress()

        self.worker = SynthesisWorker(
            tts_instance    = self.tts_engine,
            text            = text,
            speaker         = self.sidebar.speaker_name,
            language        = self.sidebar.language_code,
            speed           = self.sidebar.speed,
            pitch_semitones = self.sidebar.pitch,
            preview_mode    = preview,
        )
        self.worker.progress_update.connect(self._on_progress)
        self.worker.finished.connect(self._on_synthesis_done)
        self.worker.error.connect(self._on_synthesis_error)
        self.worker.start()

        action = "preview" if preview else "synthesis"
        self._status(f"Starting {action}…", px('accent'))

    def _run_preview(self):
        self._run_synthesis(preview=True)

    def _stop_synthesis(self):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self._status("Stopping…", px('warning'))

    def _on_progress(self, current: int, total: int, msg: str):
        self.editor.set_progress(current, total, msg)
        self._status(msg, px('text_secondary'))

    def _on_synthesis_done(self, output_path: str):
        self._last_output_path = output_path
        self.editor.set_progress(1, 1, "✓  Synthesis complete!")
        self.editor.generate_btn.setEnabled(True)
        self.editor.stop_btn.setEnabled(False)
        self.editor.download_btn.setEnabled(True)
        self._status(f"✓  Audio ready → {output_path}", px('success'))

        # Auto-play on preview
        if self.worker and self.worker.preview:
            self._play_preview(output_path)

    def _on_synthesis_error(self, msg: str):
        self._status(f"✗  {msg}", px('error'))
        self.editor.generate_btn.setEnabled(True)
        self.editor.stop_btn.setEnabled(False)
        self.editor.reset_progress()

    # ── Preview playback (system player) ─────────────────────────────
    def _play_preview(self, wav_path: str):
        try:
            import subprocess, platform
            if platform.system() == "Windows":
                os.startfile(wav_path)
            elif platform.system() == "Darwin":
                subprocess.call(["afplay", wav_path])
            else:
                subprocess.call(["aplay", wav_path])
        except Exception:
            self._status("Preview ready — open manually: " + wav_path, px('text_secondary'))

    # ── Download ──────────────────────────────────────────────────────
    def _download(self):
        if not self._last_output_path:
            return

        dest, selected_filter = QFileDialog.getSaveFileName(
            self,
            "Save Audio",
            os.path.expanduser("~/astek_tts_output"),
            "WAV Audio (*.wav);;MP3 Audio (*.mp3)",
        )
        if not dest:
            return

        try:
            if dest.endswith(".mp3") and PYDUB_AVAILABLE:
                AudioSegment.from_wav(self._last_output_path).export(
                    dest,
                    format="mp3",
                    bitrate="320k",
                    tags={"artist": "Astek TTS Studio", "comment": "Generated by XTTS v2"},
                )
            else:
                import shutil
                if not dest.endswith(".wav"):
                    dest += ".wav"
                shutil.copy2(self._last_output_path, dest)

            self._status(f"✓  Saved → {dest}", px('success'))
            QMessageBox.information(self, "Saved", f"Audio saved to:\n{dest}")

        except Exception as e:
            self._show_error("Export failed", str(e))

    # ── Helpers ───────────────────────────────────────────────────────
    def _status(self, msg: str, color: str = ""):
        self.status_bar.showMessage(msg)
        if color:
            self.status_bar.setStyleSheet(
                f"QStatusBar {{ color: {color}; background: {px('bg_secondary')}; "
                f"border-top: 1px solid {px('border')}; font-size: 12px; padding: 4px 12px; }}"
            )

    def _show_error(self, title: str, msg: str):
        dlg = QMessageBox(self)
        dlg.setWindowTitle(title)
        dlg.setText(msg)
        dlg.setIcon(QMessageBox.Icon.Warning)
        dlg.exec()

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait(3000)
        event.accept()

# ═══════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════

def main():
    # Windows HiDPI support
    if hasattr(Qt.ApplicationAttribute, 'AA_EnableHighDpiScaling'):
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_EnableHighDpiScaling, True)

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)

    # Apply dark palette at OS level
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window,          QColor(px('bg_primary')))
    palette.setColor(QPalette.ColorRole.WindowText,      QColor(px('text_primary')))
    palette.setColor(QPalette.ColorRole.Base,            QColor(px('bg_elevated')))
    palette.setColor(QPalette.ColorRole.AlternateBase,   QColor(px('bg_tertiary')))
    palette.setColor(QPalette.ColorRole.ToolTipBase,     QColor(px('bg_tertiary')))
    palette.setColor(QPalette.ColorRole.ToolTipText,     QColor(px('text_primary')))
    palette.setColor(QPalette.ColorRole.Text,            QColor(px('text_primary')))
    palette.setColor(QPalette.ColorRole.Button,          QColor(px('bg_elevated')))
    palette.setColor(QPalette.ColorRole.ButtonText,      QColor(px('text_primary')))
    palette.setColor(QPalette.ColorRole.Highlight,       QColor(px('accent')))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(px('white')))
    app.setPalette(palette)

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
