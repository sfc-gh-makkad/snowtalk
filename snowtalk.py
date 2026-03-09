#!/usr/bin/env python3
"""
Snowtalk - Voice interface for Cortex Code CLI
Snowflake branded theme
"""

import subprocess
import sys
import tempfile
import threading
import warnings
import wave
import random
from pathlib import Path

warnings.filterwarnings("ignore", message="FP16 is not supported on CPU")

import numpy as np
import pyaudio
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.live import Live
from rich.table import Table
from rich.align import Align
from rich import box
from rich.style import Style
from rich.theme import Theme
import time

# Snowflake brand colors
SNOWFLAKE_BLUE = "#29B5E8"
SNOWFLAKE_DARK = "#1E3A5F" 
SNOWFLAKE_LIGHT = "#71C4E8"

custom_theme = Theme({
    "sf.blue": SNOWFLAKE_BLUE,
    "sf.dark": SNOWFLAKE_DARK,
    "sf.light": SNOWFLAKE_LIGHT,
    "sf.accent": "bold #29B5E8",
})

console = Console(theme=custom_theme)

SAMPLE_RATE = 16000
CHUNK_SIZE = 1280
CHANNELS = 1
FORMAT = pyaudio.paInt16
SILENCE_THRESHOLD = 500
SILENCE_DURATION = 1.5
WAKE_WORD_THRESHOLD = 0.95  # Very high - requires clear pronunciation
WAKE_WORD_DETECTIONS = 3    # Require 3 detections
WAKE_WORD_WINDOW = 3.0      # Within 3 second window

STOP_PHRASES = [
    "okay done", "ok done", "okay, done", "ok, done",
    "that's all", "thats all", "that's it", "thats it",
    "i'm done", "im done", "done", "stop", "end"
]

NEW_CONVO_PHRASES = [
    "new conversation", "new chat", "start over", "start fresh",
    "reset", "clear history", "forget that"
]

LOGO = f"""[bold #29B5E8]
    ╔══════════════════════════════════════════════════════════════╗
    ║                                                              ║
    ║      ███████╗███╗   ██╗ ██████╗ ██╗    ██╗                   ║
    ║      ██╔════╝████╗  ██║██╔═══██╗██║    ██║                   ║
    ║      ███████╗██╔██╗ ██║██║   ██║██║ █╗ ██║                   ║
    ║      ╚════██║██║╚██╗██║██║   ██║██║███╗██║                   ║
    ║      ███████║██║ ╚████║╚██████╔╝╚███╔███╔╝                   ║
    ║      ╚══════╝╚═╝  ╚═══╝ ╚═════╝  ╚══╝╚══╝                    ║
    ║                                                              ║
    ║            ████████╗ █████╗ ██╗     ██╗  ██╗                 ║
    ║            ╚══██╔══╝██╔══██╗██║     ██║ ██╔╝                 ║
    ║               ██║   ███████║██║     █████╔╝                  ║
    ║               ██║   ██╔══██║██║     ██╔═██╗                  ║
    ║               ██║   ██║  ██║███████╗██║  ██╗                 ║
    ║               ╚═╝   ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝                 ║
    ║                                                              ║
    ║          [white]Voice Interface for Cortex Code[/white]      ║
    ║                                                              ║
    ╚══════════════════════════════════════════════════════════════╝
[/bold #29B5E8]"""

# Snowflake logo ASCII (simplified)
SNOWFLAKE_ICON = "[bold #29B5E8]✱[/bold #29B5E8]"
SNOWFLAKE_SMALL = "[#29B5E8]❋[/#29B5E8]"

MIC_ON = "[bold #29B5E8]🎙️[/bold #29B5E8]"
MIC_OFF = "[dim #71C4E8]🎙️[/dim #71C4E8]"
THINKING = "[bold #29B5E8]⚡[/bold #29B5E8]"
SPEAKING = "[bold white]💬[/bold white]"
DATA = "[bold #29B5E8]📊[/bold #29B5E8]"

SNOWFLAKES = ["❄", "❅", "❆", "✻", "✼", "❋", "✺", "*", "·"]
SNOW_WIDTH = 50
SNOW_HEIGHT = 5


class SnowfallEffect:
    """Animated falling snow background"""
    def __init__(self, width=SNOW_WIDTH, height=SNOW_HEIGHT):
        self.width = width
        self.height = height
        self.flakes = []
        for _ in range(15):
            self.flakes.append({
                'x': random.randint(0, width - 1),
                'y': random.randint(0, height - 1),
                'char': random.choice(SNOWFLAKES),
                'speed': random.choice([1, 1, 2])
            })
    
    def update(self):
        for flake in self.flakes:
            flake['y'] += flake['speed']
            flake['x'] += random.choice([-1, 0, 0, 1])
            if flake['y'] >= self.height:
                flake['y'] = 0
                flake['x'] = random.randint(0, self.width - 1)
                flake['char'] = random.choice(SNOWFLAKES)
            flake['x'] = flake['x'] % self.width
    
    def render(self):
        grid = [[' ' for _ in range(self.width)] for _ in range(self.height)]
        for flake in self.flakes:
            if 0 <= flake['y'] < self.height and 0 <= flake['x'] < self.width:
                grid[int(flake['y'])][int(flake['x'])] = flake['char']
        lines = []
        for row in grid:
            lines.append(f"[#71C4E8]{''.join(row)}[/#71C4E8]")
        return lines


snowfall = SnowfallEffect()


def brand_bar(width=50):
    """Snowflake brand separator"""
    return f"[#29B5E8]{'─' * width}[/#29B5E8]"


def data_flow_animation(frame):
    """Data flow animation (Snowflake-style)"""
    patterns = [
        "○ ─ ○ ─ ● ─ ○ ─ ○",
        "○ ─ ● ─ ○ ─ ● ─ ○",
        "● ─ ○ ─ ○ ─ ○ ─ ●",
        "○ ─ ● ─ ○ ─ ● ─ ○",
    ]
    return f"[#29B5E8]{patterns[frame % len(patterns)]}[/#29B5E8]"


def audio_bar(volume, width=30):
    """Snowflake-themed audio level bar"""
    normalized = min(volume / 3000, 1.0)
    filled = int(normalized * width)
    
    bar = f"[#29B5E8]{'█' * filled}[/#29B5E8][#1E3A5F]{'░' * (width - filled)}[/#1E3A5F]"
    return f"[#29B5E8]⟨[/#29B5E8]{bar}[#29B5E8]⟩[/#29B5E8]"


def pulse_animation(frame):
    """Pulse animation for listening state"""
    pulses = ["◯", "◎", "●", "◎"]
    p = pulses[frame % len(pulses)]
    return f"[#29B5E8]{p}  {p}  {p}  {p}  {p}[/#29B5E8]"


def wave_animation(frame):
    """Wave animation"""
    waves = [
        "▁ ▂ ▃ ▄ ▅ ▄ ▃ ▂ ▁",
        "▂ ▃ ▄ ▅ ▆ ▅ ▄ ▃ ▂",
        "▃ ▄ ▅ ▆ ▇ ▆ ▅ ▄ ▃",
        "▂ ▃ ▄ ▅ ▆ ▅ ▄ ▃ ▂",
    ]
    return f"[#29B5E8]{waves[frame % len(waves)]}[/#29B5E8]"


class Snowtalk:
    def __init__(self):
        self.audio = pyaudio.PyAudio()
        self.stream = None
        self.oww_model = None
        self.whisper_model = None
        self.running = False
        self.has_session = False  # Track if we have an active conversation
        
    def load_models(self):
        console.print(LOGO)
        console.print()
        console.print(Align.center(brand_bar(60)))
        console.print()
        
        with console.status(f"{SNOWFLAKE_ICON} [#29B5E8]Initializing wake word detection...[/#29B5E8]", spinner="dots"):
            try:
                import openwakeword
                from openwakeword.model import Model
                openwakeword.utils.download_models()
                self.oww_model = Model(inference_framework="onnx")
                console.print(f"  [#29B5E8]✓[/#29B5E8] [white]Wake word model loaded[/white]")
            except Exception as e:
                console.print(f"  [yellow]![/yellow] [dim]Wake word unavailable - push-to-talk enabled[/dim]")
                self.oww_model = None
        
        with console.status(f"{SNOWFLAKE_ICON} [#29B5E8]Loading speech recognition...[/#29B5E8]", spinner="dots"):
            import whisper
            self.whisper_model = whisper.load_model("base")
            console.print(f"  [#29B5E8]✓[/#29B5E8] [white]Whisper model loaded[/white]")
        
        console.print()
        console.print(Align.center(f"[bold #29B5E8]✱ Ready to connect voice to data ✱[/bold #29B5E8]"))
        console.print()
    
    def start_stream(self):
        self.stream = self.audio.open(
            format=FORMAT,
            channels=CHANNELS,
            rate=SAMPLE_RATE,
            input=True,
            frames_per_buffer=CHUNK_SIZE
        )
    
    def stop_stream(self):
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
            self.stream = None
    
    def detect_wake_word(self):
        """Listen for wake word with Snowflake visualization"""
        if not self.oww_model:
            return True
            
        self.start_stream()
        frame = 0
        detection_times = []  # Track detection timestamps
        
        try:
            with Live(console=console, refresh_per_second=8) as live:
                while self.running:
                    audio_data = np.frombuffer(
                        self.stream.read(CHUNK_SIZE, exception_on_overflow=False),
                        dtype=np.int16
                    )
                    
                    volume = np.abs(audio_data).mean()
                    prediction = self.oww_model.predict(audio_data)
                    
                    current_time = time.time()
                    
                    # Remove old detections outside the window
                    detection_times = [t for t in detection_times if current_time - t < WAKE_WORD_WINDOW]
                    
                    for model_name, score in prediction.items():
                        if "jarvis" in model_name.lower() and score > WAKE_WORD_THRESHOLD:
                            detection_times.append(current_time)
                            break
                    
                    status = Table(box=None, show_header=False, padding=(0, 1))
                    status.add_column(justify="center")
                    
                    snowfall.update()
                    for snow_line in snowfall.render():
                        status.add_row(snow_line)
                    
                    status.add_row(f"[#1E3A5F]{brand_bar(50)}[/#1E3A5F]")
                    status.add_row(f"{MIC_OFF} [#71C4E8]Listening...[/#71C4E8]")
                    status.add_row(f"    Say [bold #29B5E8]'hey jarvis'[/bold #29B5E8] to activate")
                    status.add_row(f"    {audio_bar(volume)}")
                    status.add_row(f"    {pulse_animation(frame)}")
                    status.add_row(f"[#1E3A5F]{brand_bar(50)}[/#1E3A5F]")
                    
                    live.update(Align.center(status))
                    frame += 1
                    
                    if len(detection_times) >= WAKE_WORD_DETECTIONS:
                        console.print(Align.center(f"\n[bold #29B5E8]✱ ─ ACTIVATED ─ ✱[/bold #29B5E8]\n"))
                        return True
                            
        except KeyboardInterrupt:
            return False
        finally:
            self.stop_stream()
        
        return False
    
    def record_speech(self):
        """Record with Snowflake-themed visualization"""
        self.start_stream()
        frames = []
        silent_chunks = 0
        chunks_for_silence = int(SILENCE_DURATION * SAMPLE_RATE / CHUNK_SIZE)
        min_recording_chunks = int(2.0 * SAMPLE_RATE / CHUNK_SIZE)  # Min 2 seconds before silence detection
        frame = 0
        has_heard_speech = False
        
        try:
            with Live(console=console, refresh_per_second=10) as live:
                while self.running:
                    data = self.stream.read(CHUNK_SIZE, exception_on_overflow=False)
                    frames.append(data)
                    
                    audio_data = np.frombuffer(data, dtype=np.int16)
                    volume = np.abs(audio_data).mean()
                    
                    status = Table(box=None, show_header=False, padding=(0, 1))
                    status.add_column(justify="center")
                    
                    snowfall.update()
                    for snow_line in snowfall.render():
                        status.add_row(snow_line)
                    
                    status.add_row(f"[#29B5E8]{brand_bar(50)}[/#29B5E8]")
                    status.add_row(f"{MIC_ON} [bold white]Recording[/bold white] [dim]say 'okay done' when finished[/dim]")
                    status.add_row(f"    {audio_bar(volume)}")
                    status.add_row(f"    {wave_animation(frame)}")
                    
                    if has_heard_speech and silent_chunks > 5:
                        dots = "●" * min(silent_chunks // 4, 6)
                        status.add_row(f"    [#71C4E8]Processing silence {dots}[/#71C4E8]")
                    
                    status.add_row(f"[#29B5E8]{brand_bar(50)}[/#29B5E8]")
                    
                    live.update(Align.center(status))
                    frame += 1
                    
                    # Track if we've heard any speech
                    if volume >= SILENCE_THRESHOLD:
                        has_heard_speech = True
                        silent_chunks = 0
                    else:
                        silent_chunks += 1
                    
                    # Only stop after hearing speech AND silence, with minimum recording time
                    if has_heard_speech and silent_chunks >= chunks_for_silence and len(frames) > min_recording_chunks:
                        break
                        
        except KeyboardInterrupt:
            pass
        finally:
            self.stop_stream()
        
        return b''.join(frames)
    
    def transcribe(self, audio_data):
        """Transcribe with Snowflake status"""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            temp_path = f.name
            with wave.open(f.name, 'wb') as wf:
                wf.setnchannels(CHANNELS)
                wf.setsampwidth(2)
                wf.setframerate(SAMPLE_RATE)
                wf.writeframes(audio_data)
        
        try:
            with console.status(f"{THINKING} [#29B5E8]Processing speech...[/#29B5E8]", spinner="dots"):
                result = self.whisper_model.transcribe(temp_path, language="en")
            text = result["text"].strip()
            
            for phrase in STOP_PHRASES:
                if text.lower().endswith(phrase):
                    text = text[:-(len(phrase))].strip().rstrip(',.!?')
                    break
                if text.lower() == phrase:
                    text = ""
                    break
            
            return text
        finally:
            Path(temp_path).unlink(missing_ok=True)
    
    def send_to_cortex(self, text):
        """Send to Cortex with JSON streaming for better status display"""
        import json
        
        # Check for new conversation request
        for phrase in NEW_CONVO_PHRASES:
            if phrase in text.lower():
                self.has_session = False
                console.print()
                console.print(Panel(
                    "[#29B5E8]Starting fresh conversation...[/#29B5E8]",
                    border_style="#29B5E8",
                    box=box.ROUNDED
                ))
                return
        
        console.print()
        # Show if this is a follow-up
        title = "[#29B5E8]✱ Your Query[/#29B5E8]"
        if self.has_session:
            title = "[#29B5E8]✱ Follow-up[/#29B5E8]"
        console.print(Panel(
            f"[white]{text}[/white]",
            title=title,
            border_style="#29B5E8",
            box=box.ROUNDED,
            padding=(0, 2)
        ))
        console.print()
        
        try:
            # Build command - use --continue for follow-up questions
            cmd = ["cortex", "--output-format", "stream-json", 
                   "--dangerously-allow-all-tool-calls"]
            if self.has_session:
                cmd.append("--continue")
            cmd.extend(["-p", text])
            
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1
            )
            
            # Mark that we now have an active session
            self.has_session = True
            
            start_time = time.time()
            waiting_chars = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
            char_idx = 0
            current_status = "connecting"
            has_output = False
            response_text = ""
            
            import select
            while True:
                ready, _, _ = select.select([process.stdout], [], [], 0.1)
                
                if ready:
                    line = process.stdout.readline()
                    if not line:
                        break
                    
                    line = line.strip()
                    if not line:
                        continue
                    
                    try:
                        data = json.loads(line)
                        msg_type = data.get("type", "")
                        
                        if msg_type == "assistant":
                            message = data.get("message", {})
                            content = message.get("content", [])
                            
                            for item in content:
                                item_type = item.get("type", "")
                                
                                if item_type == "thinking":
                                    thinking = item.get("thinking", "")
                                    if thinking and not has_output:
                                        console.print(f"  [#71C4E8]🧠 Thinking...[/#71C4E8]")
                                        has_output = True
                                        current_status = "thinking"
                                
                                elif item_type == "text":
                                    txt = item.get("text", "")
                                    if txt:
                                        if current_status != "responding":
                                            console.print(f"\n  [#29B5E8]┌{'─' * 48}┐[/#29B5E8]")
                                            console.print(f"  [#29B5E8]│[/#29B5E8] {DATA} [bold white]Response[/bold white]")
                                            console.print(f"  [#29B5E8]└{'─' * 48}┘[/#29B5E8]")
                                            console.print()
                                            current_status = "responding"
                                        for tline in txt.split('\n'):
                                            console.print(f"  [white]{tline}[/white]")
                                        response_text = txt
                                        has_output = True
                                
                                elif item_type == "tool_use":
                                    tool_name = item.get("name", "unknown")
                                    if current_status != "tool":
                                        console.print(f"  [#71C4E8]🔧 Using tool: {tool_name}[/#71C4E8]")
                                        current_status = "tool"
                                        has_output = True
                        
                        elif msg_type == "tool_result":
                            console.print(f"  [#71C4E8]   ✓ Tool completed[/#71C4E8]")
                        
                        elif msg_type == "result":
                            # Skip - we already printed the streaming text
                            pass
                        
                        elif msg_type == "error":
                            error = data.get("error", "Unknown error")
                            console.print(f"  [red]Error: {error}[/red]")
                            has_output = True
                            
                    except json.JSONDecodeError:
                        if line and not line.startswith("Update available"):
                            console.print(f"  {line}")
                            has_output = True
                
                else:
                    if not has_output:
                        elapsed = time.time() - start_time
                        spinner = waiting_chars[char_idx % len(waiting_chars)]
                        char_idx += 1
                        
                        status_text = {
                            "connecting": "Connecting to Cortex",
                            "thinking": "Thinking",
                            "tool": "Running tools",
                            "responding": "Generating response"
                        }.get(current_status, "Processing")
                        
                        status_msg = f"  [#29B5E8]{spinner}[/#29B5E8] [dim]{status_text}... ({elapsed:.1f}s)[/dim]"
                        console.print(status_msg, end='\r')
                
                if process.poll() is not None:
                    remaining = process.stdout.read()
                    if remaining:
                        for rline in remaining.strip().split('\n'):
                            if rline:
                                try:
                                    data = json.loads(rline)
                                    if data.get("type") == "result":
                                        result = data.get("result", "")
                                        if result:
                                            console.print()
                                            for rl in result.split('\n'):
                                                console.print(f"  [white]{rl}[/white]")
                                except:
                                    pass
                    break
            
            process.wait()
            console.print()
            console.print(Align.center(f"[#1E3A5F]{brand_bar(50)}[/#1E3A5F]"))
            
        except FileNotFoundError:
            console.print("[red]Error: 'cortex' CLI not found.[/red]")
            console.print("[dim]Install: curl -LsS https://ai.snowflake.com/static/cc-scripts/install.sh | sh[/dim]")
        except Exception as e:
            console.print(f"[red]Error: {e}[/red]")
    
    def run_push_to_talk(self):
        """Push-to-talk mode"""
        console.print(Panel(
            f"    {SNOWFLAKE_ICON} [bold white]Push-to-Talk Mode[/bold white]\n\n"
            f"    Press [bold #29B5E8]Enter[/bold #29B5E8] to start recording\n"
            f"    Say [bold #71C4E8]'okay done'[/bold #71C4E8] when finished speaking\n"
            f"    Press [bold red]Ctrl+C[/bold red] to exit",
            title=f"[#29B5E8]✱ Snowtalk[/#29B5E8]",
            border_style="#29B5E8",
            box=box.ROUNDED,
            padding=(1, 2)
        ))
        
        self.running = True
        
        try:
            while self.running:
                console.print()
                console.input(f"[#29B5E8]✱[/#29B5E8] [dim]Press Enter to speak...[/dim] ")
                
                audio_data = self.record_speech()
                if not audio_data:
                    continue
                
                text = self.transcribe(audio_data)
                if not text:
                    console.print(f"  [#71C4E8]No speech detected[/#71C4E8]")
                    continue
                
                self.send_to_cortex(text)
                
        except KeyboardInterrupt:
            self.show_goodbye()
        finally:
            self.running = False
    
    def run_wake_word(self):
        """Wake word mode with conversational follow-ups"""
        console.print(Panel(
            f"    {SNOWFLAKE_ICON} [bold white]Wake Word Mode[/bold white]\n\n"
            f"    Say [bold #29B5E8]'hey jarvis'[/bold #29B5E8] to start a conversation\n"
            f"    [dim]Continue speaking naturally for follow-ups[/dim]\n"
            f"    Say [bold #71C4E8]'okay done'[/bold #71C4E8] or stay silent to end turn\n"
            f"    Say [bold #71C4E8]'new conversation'[/bold #71C4E8] to start fresh\n"
            f"    Press [bold red]Ctrl+C[/bold red] to exit",
            title=f"[#29B5E8]✱ Snowtalk[/#29B5E8]",
            border_style="#29B5E8",
            box=box.ROUNDED,
            padding=(1, 2)
        ))
        
        self.running = True
        in_conversation = False
        
        try:
            while self.running:
                console.print()
                
                # If in conversation, skip wake word and go straight to recording
                if in_conversation:
                    console.print(Align.center(f"[#29B5E8]✱ Ready for follow-up (say 'new conversation' to reset) ✱[/#29B5E8]"))
                    time.sleep(0.5)  # Brief pause before listening
                else:
                    if not self.detect_wake_word():
                        continue
                
                audio_data = self.record_speech()
                if not audio_data:
                    in_conversation = False
                    continue
                
                text = self.transcribe(audio_data)
                if not text:
                    console.print(f"  [#71C4E8]No speech detected - ending conversation[/#71C4E8]")
                    in_conversation = False
                    continue
                
                # Check if user wants to end conversation
                if text.lower() in ["goodbye", "bye", "exit", "quit", "stop talking"]:
                    console.print(f"  [#71C4E8]Ending conversation mode[/#71C4E8]")
                    in_conversation = False
                    continue
                
                self.send_to_cortex(text)
                in_conversation = True  # Stay in conversation mode after response
                    
        except KeyboardInterrupt:
            self.show_goodbye()
        finally:
            self.running = False
    
    def show_goodbye(self):
        """Snowflake farewell"""
        console.print()
        console.print(Align.center(f"[#29B5E8]{brand_bar(40)}[/#29B5E8]"))
        console.print()
        console.print(Align.center(f"[bold #29B5E8]✱[/bold #29B5E8] [white]Session ended[/white] [bold #29B5E8]✱[/bold #29B5E8]"))
        console.print(Align.center(f"[#71C4E8]Powered by Snowflake[/#71C4E8]"))
        console.print()
        console.print(Align.center(f"[#29B5E8]{brand_bar(40)}[/#29B5E8]"))
        console.print()
    
    def run(self):
        self.load_models()
        
        if self.oww_model:
            self.run_wake_word()
        else:
            self.run_push_to_talk()
    
    def cleanup(self):
        self.stop_stream()
        self.audio.terminate()


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Snowtalk - Voice interface for Cortex Code")
    parser.add_argument("--ptt", "--push-to-talk", action="store_true", 
                        help="Use push-to-talk mode (press Enter to speak)")
    args = parser.parse_args()
    
    console.clear()
    app = Snowtalk()
    try:
        if args.ptt:
            app.load_models()
            app.run_push_to_talk()
        else:
            app.run()
    finally:
        app.cleanup()


if __name__ == "__main__":
    main()
