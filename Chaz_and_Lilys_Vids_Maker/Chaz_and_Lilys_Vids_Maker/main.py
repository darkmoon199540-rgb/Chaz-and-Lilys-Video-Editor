import sys
import subprocess
from pathlib import Path

import imageio_ffmpeg
from PySide6.QtCore import Qt, QUrl, QThread, Signal
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QListWidget, QListWidgetItem, QFileDialog, QLabel,
    QMessageBox, QSplitter, QFrame, QSlider, QProgressDialog
)
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget

APP_NAME = "Chaz and Lily's Vids Maker"
VIDEO_FILTER = "Videos (*.mp4 *.mov *.mkv *.avi *.webm *.m4v *.wmv);;All files (*.*)"


def timestamp(ms):
    total = max(0, int(ms // 1000))
    hours, rem = divmod(total, 3600)
    minutes, seconds = divmod(rem, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


class ExportWorker(QThread):
    progress = Signal(int, str)
    completed = Signal(bool, str)

    def __init__(self, clips, output_dir, parent=None):
        super().__init__(parent)
        self.clips = clips
        self.output_dir = Path(output_dir)

    def run(self):
        try:
            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
            total = len(self.clips)
            for index, clip in enumerate(self.clips, start=1):
                source = clip["source"]
                start = clip["start"] / 1000.0
                end = clip["end"] / 1000.0
                duration = end - start
                safe_stem = Path(source).stem
                filename = f"{index:02d}_{safe_stem}_highlight.mp4"
                output = self.output_dir / filename
                self.progress.emit(int((index - 1) / total * 100),
                                   f"Exporting clip {index} of {total}: {filename}")
                command = [
                    ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                    "-ss", f"{start:.3f}", "-i", source, "-t", f"{duration:.3f}",
                    "-map", "0:v:0", "-map", "0:a?",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                    "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(output)
                ]
                result = subprocess.run(command, capture_output=True, text=True)
                if result.returncode != 0:
                    raise RuntimeError(result.stderr[-2500:] or "FFmpeg export failed.")
            self.progress.emit(100, "All highlights exported.")
            self.completed.emit(True, str(self.output_dir))
        except Exception as exc:
            self.completed.emit(False, str(exc))


class VideoEditor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1440, 900)
        self.media_files = []
        self.current_source = None
        self.mark_in = None
        self.mark_out = None
        self.highlights = []
        self.export_worker = None
        self.progress_dialog = None

        self.player = QMediaPlayer(self)
        self.audio_output = QAudioOutput(self)
        self.player.setAudioOutput(self.audio_output)
        self.player.positionChanged.connect(self.position_changed)
        self.player.durationChanged.connect(self.duration_changed)
        self.player.playbackStateChanged.connect(self.playback_changed)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(16, 14, 16, 16)
        layout.setSpacing(12)

        header = QHBoxLayout()
        brand = QLabel("CHAZ <span style='color:#9b7cff'>&</span> LILY'S VIDS MAKER")
        brand.setObjectName("brand")
        subtitle = QLabel("GAMING HIGHLIGHT STUDIO")
        subtitle.setObjectName("subtitle")
        header.addWidget(brand)
        header.addStretch()
        header.addWidget(subtitle)
        layout.addLayout(header)

        splitter = QSplitter(Qt.Horizontal)
        layout.addWidget(splitter, 1)

        preview_panel = QFrame()
        preview_panel.setObjectName("panel")
        preview_layout = QVBoxLayout(preview_panel)
        preview_layout.addWidget(self.section("VIDEO PREVIEW"))
        self.video_widget = QVideoWidget()
        self.video_widget.setMinimumSize(600, 340)
        self.player.setVideoOutput(self.video_widget)
        preview_layout.addWidget(self.video_widget, 1)

        controls = QHBoxLayout()
        self.play_button = QPushButton("▶  Play")
        self.play_button.clicked.connect(self.toggle_play)
        controls.addWidget(self.play_button)
        self.time_label = QLabel("00:00:00 / 00:00:00")
        self.time_label.setObjectName("time")
        controls.addStretch()
        controls.addWidget(self.time_label)
        preview_layout.addLayout(controls)

        self.seek_slider = QSlider(Qt.Horizontal)
        self.seek_slider.setRange(0, 0)
        self.seek_slider.sliderMoved.connect(self.player.setPosition)
        preview_layout.addWidget(self.seek_slider)

        mark_controls = QHBoxLayout()
        self.in_label = QLabel("IN: --:--:--")
        self.out_label = QLabel("OUT: --:--:--")
        mark_in_btn = QPushButton("Set Start")
        mark_in_btn.clicked.connect(self.set_mark_in)
        mark_out_btn = QPushButton("Set End")
        mark_out_btn.clicked.connect(self.set_mark_out)
        add_clip_btn = QPushButton("＋ Add Highlight")
        add_clip_btn.setObjectName("accent")
        add_clip_btn.clicked.connect(self.add_highlight)
        mark_controls.addWidget(mark_in_btn)
        mark_controls.addWidget(self.in_label)
        mark_controls.addSpacing(10)
        mark_controls.addWidget(mark_out_btn)
        mark_controls.addWidget(self.out_label)
        mark_controls.addStretch()
        mark_controls.addWidget(add_clip_btn)
        preview_layout.addLayout(mark_controls)
        splitter.addWidget(preview_panel)

        media_panel = QFrame()
        media_panel.setObjectName("panel")
        media_layout = QVBoxLayout(media_panel)
        media_layout.addWidget(self.section("YOUR RECORDINGS"))
        self.media_list = QListWidget()
        self.media_list.itemDoubleClicked.connect(self.preview_selected)
        media_layout.addWidget(self.media_list, 1)
        import_btn = QPushButton("＋ Import Video")
        import_btn.clicked.connect(self.import_media)
        media_layout.addWidget(import_btn)
        preview_btn = QPushButton("Preview Selected")
        preview_btn.clicked.connect(self.preview_selected)
        media_layout.addWidget(preview_btn)
        splitter.addWidget(media_panel)
        splitter.setSizes([1000, 350])

        highlights_panel = QFrame()
        highlights_panel.setObjectName("panel")
        highlights_layout = QVBoxLayout(highlights_panel)
        top = QHBoxLayout()
        top.addWidget(self.section("HIGHLIGHTS QUEUE"))
        top.addStretch()
        self.highlight_count = QLabel("0 clips")
        self.highlight_count.setObjectName("subtitle")
        top.addWidget(self.highlight_count)
        highlights_layout.addLayout(top)
        self.highlight_list = QListWidget()
        self.highlight_list.setMinimumHeight(130)
        highlights_layout.addWidget(self.highlight_list, 1)
        bottom = QHBoxLayout()
        remove_btn = QPushButton("Remove Selected Highlight")
        remove_btn.setObjectName("secondary")
        remove_btn.clicked.connect(self.remove_highlight)
        bottom.addWidget(remove_btn)
        bottom.addStretch()
        export_btn = QPushButton("Export All Highlights")
        export_btn.setObjectName("accent")
        export_btn.clicked.connect(self.export_highlights)
        bottom.addWidget(export_btn)
        highlights_layout.addLayout(bottom)
        layout.addWidget(highlights_panel)

        self.setStyleSheet("""
            QWidget { background: #11111a; color: #eeeeF7; font-family: Segoe UI; font-size: 10pt; }
            QMainWindow { background: #0b0b12; }
            #brand { font-size: 20pt; font-weight: 800; letter-spacing: 1px; color: white; }
            #subtitle { color: #aaa6bd; font-weight: 600; }
            #panel { background: #191927; border: 1px solid #303047; border-radius: 12px; }
            #sectionTitle { color: #b9a7ff; font-weight: 800; letter-spacing: 2px; }
            QListWidget { background: #10101a; border: 1px solid #34344d; border-radius: 8px; padding: 6px; }
            QListWidget::item { padding: 9px; border-bottom: 1px solid #29293b; }
            QListWidget::item:selected { background: #45356e; border-radius: 5px; }
            QPushButton { background: #29293d; border: 1px solid #454561; border-radius: 7px; padding: 9px 13px; font-weight: 600; }
            QPushButton:hover { background: #393953; }
            QPushButton#accent { background: #7654d6; border-color: #9878f5; color: white; padding-left: 18px; padding-right: 18px; }
            QPushButton#secondary { background: transparent; color: #c3bfd2; }
            QVideoWidget { background: #050508; border: 1px solid #34344d; border-radius: 8px; }
            QSlider::groove:horizontal { height: 6px; background: #34344d; border-radius: 3px; }
            QSlider::handle:horizontal { background: #a88aff; width: 14px; margin: -5px 0; border-radius: 7px; }
            #time { color: #d6caff; font-weight: 700; }
        """)

    def section(self, text):
        label = QLabel(text)
        label.setObjectName("sectionTitle")
        return label

    def import_media(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Import gaming recordings", "", VIDEO_FILTER)
        for filename in files:
            if filename not in self.media_files:
                self.media_files.append(filename)
                self.media_list.addItem(Path(filename).name)
        if files:
            self.statusBar().showMessage(f"{len(self.media_files)} recording(s) loaded. Double-click one to preview.", 6000)

    def preview_selected(self):
        row = self.media_list.currentRow()
        if row < 0:
            return
        self.current_source = self.media_files[row]
        self.mark_in = None
        self.mark_out = None
        self.in_label.setText("IN: --:--:--")
        self.out_label.setText("OUT: --:--:--")
        self.player.setSource(QUrl.fromLocalFile(self.current_source))
        self.player.play()
        self.play_button.setText("Ⅱ  Pause")
        self.statusBar().showMessage(f"Playing {Path(self.current_source).name}", 5000)

    def toggle_play(self):
        if self.player.playbackState() == QMediaPlayer.PlayingState:
            self.player.pause()
        elif self.current_source:
            self.player.play()
        else:
            self.statusBar().showMessage("Import and preview a recording first.", 5000)

    def playback_changed(self, state):
        self.play_button.setText("Ⅱ  Pause" if state == QMediaPlayer.PlayingState else "▶  Play")

    def duration_changed(self, duration):
        self.seek_slider.setRange(0, max(0, duration))
        self.update_time()

    def position_changed(self, position):
        if not self.seek_slider.isSliderDown():
            self.seek_slider.setValue(position)
        self.update_time()

    def update_time(self):
        self.time_label.setText(f"{timestamp(self.player.position())} / {timestamp(self.player.duration())}")

    def set_mark_in(self):
        if not self.current_source:
            QMessageBox.information(self, "No recording", "Import and preview a recording first.")
            return
        self.mark_in = self.player.position()
        self.in_label.setText("IN: " + timestamp(self.mark_in))

    def set_mark_out(self):
        if not self.current_source:
            QMessageBox.information(self, "No recording", "Import and preview a recording first.")
            return
        self.mark_out = self.player.position()
        self.out_label.setText("OUT: " + timestamp(self.mark_out))

    def add_highlight(self):
        if not self.current_source:
            QMessageBox.information(self, "No recording", "Import and preview a recording first.")
            return
        if self.mark_in is None or self.mark_out is None:
            QMessageBox.information(self, "Set both markers", "Move to the beginning of the moment and click Set Start. Then move to the end and click Set End.")
            return
        if self.mark_out <= self.mark_in:
            QMessageBox.warning(self, "Check your markers", "The End marker must be later than the Start marker.")
            return
        clip = {"source": self.current_source, "start": self.mark_in, "end": self.mark_out}
        self.highlights.append(clip)
        item = QListWidgetItem(
            f"{Path(self.current_source).name}   |   {timestamp(self.mark_in)} → {timestamp(self.mark_out)}   |   {timestamp(self.mark_out - self.mark_in)}"
        )
        self.highlight_list.addItem(item)
        self.highlight_count.setText(f"{len(self.highlights)} clips")
        self.statusBar().showMessage("Highlight added to your export queue.", 4000)

    def remove_highlight(self):
        row = self.highlight_list.currentRow()
        if row >= 0:
            self.highlight_list.takeItem(row)
            del self.highlights[row]
            self.highlight_count.setText(f"{len(self.highlights)} clips")

    def export_highlights(self):
        if not self.highlights:
            QMessageBox.information(self, "No highlights yet", "Add at least one highlight before exporting.")
            return
        output_dir = QFileDialog.getExistingDirectory(self, "Choose a folder for your highlight clips")
        if not output_dir:
            return
        self.setEnabled(False)
        self.progress_dialog = QProgressDialog("Preparing your highlights...", None, 0, 100, self)
        self.progress_dialog.setWindowTitle("Exporting Highlights")
        self.progress_dialog.setWindowModality(Qt.WindowModal)
        self.progress_dialog.setCancelButton(None)
        self.progress_dialog.show()
        self.export_worker = ExportWorker(list(self.highlights), output_dir, self)
        self.export_worker.progress.connect(self.export_progress)
        self.export_worker.completed.connect(self.export_finished)
        self.export_worker.start()

    def export_progress(self, value, message):
        if self.progress_dialog:
            self.progress_dialog.setValue(value)
            self.progress_dialog.setLabelText(message)

    def export_finished(self, success, message):
        if self.progress_dialog:
            self.progress_dialog.close()
            self.progress_dialog = None
        self.setEnabled(True)
        if success:
            QMessageBox.information(self, "Highlights exported!", f"Your {len(self.highlights)} highlight clip(s) were saved in:\n{message}")
        else:
            QMessageBox.critical(self, "Export failed", message)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = VideoEditor()
    window.show()
    sys.exit(app.exec())
