# JARVIS Voice Assistant with Native Window

This implementation adds a native desktop window for the JARVIS voice assistant that appears on top of all other windows when the assistant is activated.

## Features

- Native desktop window that appears/disappears based on assistant state
- Frameless, minimal design that stays on top of other windows
- Positionable in the corner of the screen
- Uses the existing web interface (HTML/CSS/JS) wrapped in a native window
- No need to open a browser

## Files

- `jarvis_gui.py` - Main entry point for the native window version
- `web_server.py` - Updated to include window management functions
- `start_jarvis_gui.bat` - Batch file to easily start the native window version
- `test_window.py` - Test script to verify window functionality
- `test_window.bat` - Batch file to run the window test

## How It Works

1. The Flask web server runs in a background thread
2. A native window is created using pywebview that loads the local web interface
3. The window is initially hidden
4. When the assistant is activated (wake word detected), the window appears
5. When the assistant finishes responding, the window hides again

## Usage

### Run the native window version:

```
python jarvis_gui.py
```

Or use the batch file:
```
start_jarvis_gui.bat
```

### Test the window functionality:

```
python test_window.py
```

Or use the batch file:
```
test_window.bat
```

## Configuration

The window can be configured in `web_server.py` in the `create_window()` function:

- `width` and `height` - Window dimensions
- `frameless` - Removes window borders and title bar
- `on_top` - Keeps window above other windows
- `hidden` - Starts the window hidden
- `x` and `y` - Initial window position

## Dependencies

- pywebview
- Flask
- All existing JARVIS dependencies

The pywebview library uses the system's native web rendering engine (Edge WebView2 on Windows, Cocoa WKWebView on macOS, GTK WebKit2 on Linux).