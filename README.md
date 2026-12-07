# JARVIS — Personal AI Assistant

A real-time voice AI that can hear, see, speak, and control your computer. Built on the Gemini Live API with Python and PyQt6.

## What It Does

- Real-time voice conversation with AI
- Holographic animated avatar with lip-sync
- System automation (volume, brightness, WiFi, dark mode)
- File management and organization
- Web search and browser automation
- Screen capture and camera input
- Persistent memory across sessions
- Plugin system for custom tools
- Remote control from your phone
- Wake word activation ("Hey Jarvis")

## Quick Start

### Requirements

- Python 3.11, 3.12, or 3.13
- Gemini API key — get one free at [Google AI Studio](https://aistudio.google.com/apikey)
- Microphone and speakers

### Install

```bash
git clone https://github.com/MOEINV373/moein-jarvis.git
cd moein-jarvis
python setup.py
python main.py
```

Enter your Gemini API key when prompted on first launch.

## How It Works

Built on the Gemini Live API for native audio streaming — no text-to-speech lag, no subscription fees. The assistant processes voice in real-time and can control your system through 18 built-in tools.

### Architecture

```
main.py              Session engine and audio pipeline
ui/                  PyQt6 interface (HUD, overlays, widgets)
core/                Infrastructure (Gemini client, avatar, audio)
actions/             Built-in tools (18 modules)
memory/              Persistent storage and configuration
plugins/             Custom extensions
dashboard/           Remote control interface
```

## Customization

- Change voice (5 Gemini prebuilt voices)
- Pick accent color with hue wheel
- Enable/disable plugins
- Configure audio devices
- Adjust HUD style (face or reactor core)

## License

CC BY-NC 4.0

This is a fork of MARK LIV — JARVIS by FatihMakes, maintained by
[MOEINV373](https://github.com/MOEINV373), with modifications and new code
added. Original copyright and attribution retained; see [LICENSE](LICENSE).
