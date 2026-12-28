CHAZ AND LILY'S VIDS MAKER
Windows starter project

WHAT THIS FIRST VERSION DOES
- Dark gaming-inspired desktop interface
- Imports video, audio, and image files into Project Media
- Previews supported video/audio files
- Adds video/audio files to a simple ordered timeline
- Reorders and removes timeline clips
- Exports a basic MP4 by joining compatible timeline media using FFmpeg

IMPORTANT LIMITATIONS
This is an early starter build, not a full nonlinear editor yet.
- The first export workflow joins files; it does not yet provide clip trimming,
  transitions, multiple synchronized tracks, image overlays, or title rendering.
- FFmpeg's concat workflow is most reliable when source clips have compatible
  codecs, frame rates, dimensions, and audio layouts.
- Image files can be imported, but image overlays are not implemented yet.
- Video preview depends on the media codecs supported by your Windows/Qt setup.

INSTALL
1. Install Python 3.10 or newer from https://www.python.org/downloads/
   During setup, enable "Add Python to PATH".
2. Open this project folder in File Explorer.
3. Double-click RUN_APP.bat.
   The first run installs the PySide6 dependency automatically.
4. To export videos, install FFmpeg and add its bin folder to Windows PATH:
   https://ffmpeg.org/download.html
   Then close and reopen the app.

RUN MANUALLY
Open Command Prompt in this folder and run:
    py -m pip install -r requirements.txt
    py main.py

NEXT DEVELOPMENT MILESTONES
1. Real clip trimming and splitting
2. Separate video and audio tracks with drag-and-drop
3. Timeline playback and playhead
4. Text/title overlays and image layers
5. Transitions, volume controls, and fade in/out
6. Project save/open
7. Export presets for YouTube 1080p and TikTok 9:16


BUILD A WINDOWS EXE
1. On a Windows PC, install Python 3.10 or newer.
2. Extract this ZIP.
3. Double-click BUILD_EXE.bat.
4. When it finishes, find the application here:
       dist\Chaz and Lily's Vids Maker\Chaz and Lily's Vids Maker.exe
   (PyInstaller's default output is an app folder containing the EXE and
   required support files. Keep the whole folder together.)
5. To create a single-file EXE instead, replace the PyInstaller command in
   BUILD_EXE.bat with:
       py -m PyInstaller --noconfirm --clean --windowed --onefile --name "Chaz and Lily's Vids Maker" main.py

NOTE
A genuine Windows .exe needs to be built on Windows for the most reliable
result. This environment cannot compile and test a native Windows executable.
The ZIP contains the source and a Windows build script that creates it locally.
FFmpeg is still needed for video exporting and must be installed separately.
