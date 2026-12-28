import sys
import shutil
import subprocess
import tempfile
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QListWidget, QFileDialog, QLabel, QMessageBox,
    QSplitter, QFrame, QProgressDialog
)
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget


APP_NAME = "Chaz and Lily's Vids Maker"


class VideoEditor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1280, 800)
        self.media_files = []

        self.player = QMediaPlayer(self)
        self.audio_output = QAudioOutput(self)
        self.player.setAudioOutput(self.audio_output)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        header = QHBoxLayout()
        brand = QLabel("CHAZ <span style='color:#9b7cff'>&</span> LILY'S VIDS MAKER")
        brand.setObjectName("brand")
        subtitle = QLabel("A little studio for your gaming videos")
        subtitle.setObjectName("subtitle")
        header.addWidget(brand)
        header.addStretch()
        header.addWidget(subtitle)
        layout.addLayout(header)

        splitter = QSplitter()
        layout.addWidget(splitter, 1)

        preview_panel = QFrame()
        preview_panel.setObjectName("panel")
        preview_layout = QVBoxLayout(preview_panel)
        preview_title = QLabel("PREVIEW")
        preview_title.setObjectName("sectionTitle")
        preview_layout.addWidget(preview_title)

        self.video_widget = QVideoWidget()
        self.video_widget.setMinimumSize(640, 360)
        self.player.setVideoOutput(self.video_widget)
        preview_layout.addWidget(self.video_widget, 1)

        controls = QHBoxLayout()
        self.now_playing = QLabel("Import a video to begin.")
        controls.addWidget(self.now_playing, 1)
        self.play_button = QPushButton("▶  Play")
        self.play_button.clicked.connect(self.toggle_play)
        controls.addWidget(self.play_button)
        preview_layout.addLayout(controls)
        splitter.addWidget(preview_panel)

        media_panel = QFrame()
        media_panel.setObjectName("panel")
        media_layout = QVBoxLayout(media_panel)
        media_title = QLabel("PROJECT MEDIA")
        media_title.setObjectName("sectionTitle")
        media_layout.addWidget(media_title)
        self.media_list = QListWidget()
        self.media_list.itemDoubleClicked.connect(self.preview_selected)
        media_layout.addWidget(self.media_list, 1)

        buttons = QHBoxLayout()
        add_button = QPushButton("+ Import")
        add_button.clicked.connect(self.import_media)
        buttons.addWidget(add_button)
        preview_button = QPushButton("Preview")
        preview_button.clicked.connect(self.preview_selected)
        buttons.addWidget(preview_button)
        media_layout.addLayout(buttons)

        remove_button = QPushButton("Remove from project")
        remove_button.setObjectName("secondary")
        remove_button.clicked.connect(self.remove_selected)
        media_layout.addWidget(remove_button)
        splitter.addWidget(media_panel)
        splitter.setSizes([850, 360])

        timeline_panel = QFrame()
        timeline_panel.setObjectName("panel")
        timeline_layout = QVBoxLayout(timeline_panel)
        timeline_header = QHBoxLayout()
        timeline_title = QLabel("TIMELINE")
        timeline_title.setObjectName("sectionTitle")
        timeline_header.addWidget(timeline_title)
        timeline_header.addStretch()
        self.timeline_status = QLabel("Your edit will appear here.")
        timeline_header.addWidget(self.timeline_status)
        timeline_layout.addLayout(timeline_header)

        self.timeline_list = QListWidget()
        self.timeline_list.setMinimumHeight(100)
        timeline_layout.addWidget(self.timeline_list)
        timeline_buttons = QHBoxLayout()
        add_to_timeline = QPushButton("Add selected media to timeline")
        add_to_timeline.clicked.connect(self.add_to_timeline)
        timeline_buttons.addWidget(add_to_timeline)
        move_up = QPushButton("↑")
        move_up.setMaximumWidth(44)
        move_up.clicked.connect(lambda: self.move_clip(-1))
        timeline_buttons.addWidget(move_up)
        move_down = QPushButton("↓")
        move_down.setMaximumWidth(44)
        move_down.clicked.connect(lambda: self.move_clip(1))
        timeline_buttons.addWidget(move_down)
        remove_clip = QPushButton("Remove clip")
        remove_clip.setObjectName("secondary")
        remove_clip.clicked.connect(self.remove_clip)
        timeline_buttons.addWidget(remove_clip)
        timeline_buttons.addStretch()
        export_button = QPushButton("Export video")
        export_button.setObjectName("accent")
        export_button.clicked.connect(self.export_video)
        timeline_buttons.addWidget(export_button)
        timeline_layout.addLayout(timeline_buttons)
        layout.addWidget(timeline_panel)

        self.setStyleSheet("""
            QWidget { background: #11111a; color: #eeeeF7; font-family: Segoe UI; font-size: 10pt; }
            QMainWindow { background: #0b0b12; }
            #brand { font-size: 20pt; font-weight: 800; letter-spacing: 1px; color: #ffffff; }
            #subtitle { color: #aaa6bd; }
            #panel { background: #191927; border: 1px solid #303047; border-radius: 12px; }
            #sectionTitle { color: #b9a7ff; font-weight: 800; letter-spacing: 2px; }
            QListWidget { background: #10101a; border: 1px solid #34344d; border-radius: 8px; padding: 6px; }
            QListWidget::item { padding: 9px; border-bottom: 1px solid #29293b; }
            QListWidget::item:selected { background: #45356e; border-radius: 5px; }
            QPushButton { background: #29293d; border: 1px solid #454561; border-radius: 7px; padding: 9px 13px; font-weight: 600; }
            QPushButton:hover { background: #393953; }
            QPushButton#accent { background: #7654d6; border-color: #9878f5; color: white; padding-left: 20px; padding-right: 20px; }
            QPushButton#accent:hover { background: #8969e8; }
            QPushButton#secondary { background: transparent; color: #c3bfd2; }
            QVideoWidget { background: #050508; border: 1px solid #34344d; border-radius: 8px; }
        """)

    def import_media(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "Import media", "",
            "Media files (*.mp4 *.mov *.mkv *.avi *.webm *.m4v *.mp3 *.wav *.m4a *.png *.jpg *.jpeg);;All files (*.*)"
        )
        for filename in files:
            path = Path(filename)
            if filename not in self.media_files:
                self.media_files.append(filename)
                self.media_list.addItem(path.name)
        self.now_playing.setText(f"{len(self.media_files)} media file(s) in project.")

    def preview_selected(self):
        row = self.media_list.currentRow()
        if row < 0:
            return
        filename = self.media_files[row]
        suffix = Path(filename).suffix.lower()
        if suffix in {".png", ".jpg", ".jpeg"}:
            QMessageBox.information(self, "Image imported", "This image is in your project media. Image overlays will be added in a later version.")
            return
        self.player.setSource(QUrl.fromLocalFile(filename))
        self.player.play()
        self.play_button.setText("Ⅱ  Pause")
        self.now_playing.setText(Path(filename).name)

    def toggle_play(self):
        if self.player.isPlaying():
            self.player.pause()
            self.play_button.setText("▶  Play")
        else:
            self.player.play()
            self.play_button.setText("Ⅱ  Pause")

    def remove_selected(self):
        row = self.media_list.currentRow()
        if row >= 0:
            del self.media_files[row]
            self.media_list.takeItem(row)
            self.now_playing.setText(f"{len(self.media_files)} media file(s) in project.")

    def add_to_timeline(self):
        row = self.media_list.currentRow()
        if row < 0:
            QMessageBox.information(self, "Choose media", "Select a file in Project Media first.")
            return
        filename = self.media_files[row]
        if Path(filename).suffix.lower() in {".png", ".jpg", ".jpeg"}:
            QMessageBox.information(self, "Not available yet", "Image overlays are planned for a future version. Add a video or audio file for now.")
            return
        self.timeline_list.addItem(filename)
        self.timeline_status.setText(f"{self.timeline_list.count()} clip(s) on timeline")

    def move_clip(self, direction):
        row = self.timeline_list.currentRow()
        target = row + direction
        if row < 0 or target < 0 or target >= self.timeline_list.count():
            return
        item = self.timeline_list.takeItem(row)
        self.timeline_list.insertItem(target, item)
        self.timeline_list.setCurrentRow(target)

    def remove_clip(self):
        row = self.timeline_list.currentRow()
        if row >= 0:
            self.timeline_list.takeItem(row)
            self.timeline_status.setText(f"{self.timeline_list.count()} clip(s) on timeline")

    def export_video(self):
        if self.timeline_list.count() == 0:
            QMessageBox.information(self, "Nothing to export", "Add at least one video or audio file to the timeline first.")
            return
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            QMessageBox.warning(
                self, "FFmpeg is required",
                "The editor needs FFmpeg to export videos. Install FFmpeg and add it to your Windows PATH, then restart this app. See README.txt for instructions."
            )
            return

        output, _ = QFileDialog.getSaveFileName(self, "Export video", "my_video.mp4", "MP4 video (*.mp4)")
        if not output:
            return
        if not output.lower().endswith(".mp4"):
            output += ".mp4"

        paths = [self.timeline_list.item(i).text() for i in range(self.timeline_list.count())]
        # The concat demuxer works best when clips share compatible codecs and dimensions.
        # Re-encoding normalizes the final output to a widely compatible H.264/AAC MP4.
        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                list_file = Path(temp_dir) / "clips.txt"
                with list_file.open("w", encoding="utf-8") as f:
                    for path in paths:
                        safe_path = Path(path).resolve().as_posix().replace("'", r"'\''")
                        f.write(f"file '{safe_path}'\n")
                command = [
                    ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(list_file),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", output
                ]
                result = subprocess.run(command, capture_output=True, text=True)
                if result.returncode != 0:
                    details = result.stderr[-2500:] if result.stderr else "Unknown FFmpeg error."
                    QMessageBox.critical(self, "Export failed", "FFmpeg could not combine these files.\n\n" + details)
                    return
            QMessageBox.information(self, "Export complete", f"Your video was exported to:\n{output}")
        except Exception as exc:
            QMessageBox.critical(self, "Export error", str(exc))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = VideoEditor()
    window.show()
    sys.exit(app.exec())
