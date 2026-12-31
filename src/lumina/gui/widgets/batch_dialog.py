from pathlib import Path

from PySide6.QtCore import QObject, QThread, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
)

from lumina.core.batch_service import (
    batch_targets,
    find_photos,
    largest_stl_bytes,
    run_batch,
)
from lumina.core.mesh_file import MESH_SUFFIXES
from lumina.core.stl_service import LARGE_STL_BYTES
from lumina.gui.widgets.export import confirm_large_file


class BatchWorker(QObject):
    measured = Signal(object)  # largest STL in bytes, too big for a Qt int
    progress = Signal(int, str)  # number of photos done, error message or ""
    finished = Signal()

    def __init__(self, build, photos, targets, settings):
        super().__init__()
        self.args = (build, photos, targets, settings)
        self.stopped = False

    def measure(self):
        _, photos, _, settings = self.args
        self.measured.emit(largest_stl_bytes(photos, settings))

    def run(self):
        for done, error in enumerate(run_batch(*self.args), start=1):
            self.progress.emit(done, str(error) if error else "")
            if self.stopped:
                break
        self.finished.emit()


class BatchDialog(QDialog):
    """Makes a model of every photo in a folder, all with the same settings."""

    size_accepted = Signal()

    def __init__(self, parent, build, settings: dict):
        super().__init__(parent)
        self.build = build
        self.settings = settings
        self.photos: list[Path] = []
        self.failed = 0
        self.folder_buttons: list[QPushButton] = []
        self.worker: BatchWorker | None = None
        self.worker_thread: QThread | None = None

        self.setWindowTitle("Convert a Folder")
        self.setMinimumWidth(520)
        layout = QVBoxLayout(self)
        intro = QLabel(
            "Makes a model of every photo in a folder, with the settings of the "
            "Lithophane tab. Subfolders are skipped."
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        grid = QGridLayout()
        self.edit_source = self.add_folder_row(grid, 0, "Photos:")
        self.edit_target = self.add_folder_row(grid, 1, "Save to:")
        self.edit_source.textChanged.connect(self.on_source_changed)
        grid.addWidget(QLabel("Format:"), 2, 0)
        self.combo_format = QComboBox()
        self.combo_format.addItems([suffix[1:].upper() for suffix in MESH_SUFFIXES])
        grid.addWidget(self.combo_format, 2, 1)
        layout.addLayout(grid)

        self.progress_bar = QProgressBar()
        self.progress_bar.hide()
        layout.addWidget(self.progress_bar)
        self.label_status = QLabel("Choose the folder with your photos.")
        self.label_status.setWordWrap(True)
        layout.addWidget(self.label_status)
        self.text_errors = QPlainTextEdit()
        self.text_errors.setReadOnly(True)
        self.text_errors.hide()
        layout.addWidget(self.text_errors)

        buttons = QHBoxLayout()
        buttons.addStretch()
        self.btn_start = QPushButton("Convert")
        self.btn_start.setEnabled(False)
        self.btn_start.clicked.connect(self.start)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.close)
        buttons.addWidget(self.btn_start)
        buttons.addWidget(self.btn_close)
        layout.addLayout(buttons)

    def add_folder_row(self, grid: QGridLayout, row: int, label: str) -> QLineEdit:
        edit = QLineEdit()
        edit.setReadOnly(True)
        button = QPushButton("Choose...")

        def choose():
            folder = QFileDialog.getExistingDirectory(self, label, edit.text())
            if folder:
                edit.setText(folder)

        button.clicked.connect(choose)
        self.folder_buttons.append(button)
        grid.addWidget(QLabel(label), row, 0)
        grid.addWidget(edit, row, 1)
        grid.addWidget(button, row, 2)
        return edit

    def on_source_changed(self, folder: str):
        try:
            self.photos = find_photos(folder)
        except OSError as e:
            self.photos = []
            self.label_status.setText(str(e))
        else:
            count = len(self.photos)
            self.label_status.setText(
                f"Photos found: {count}" if count else "This folder has no photos."
            )
        if not self.edit_target.text():
            self.edit_target.setText(folder)
        self.btn_start.setEnabled(bool(self.photos))

    def confirm_overwrite(self, count: int) -> bool:
        answer = QMessageBox.question(
            self,
            "Replace files",
            f"{count} files with the same name are already in the folder.\n\n"
            "Replace them?",
        )
        return answer == QMessageBox.Yes

    def start(self):
        if self.worker_thread:
            self.worker.stopped = True
            self.btn_start.setEnabled(False)
            self.label_status.setText("Stopping after this photo...")
            return

        suffix = f".{self.combo_format.currentText().lower()}"
        targets = batch_targets(self.photos, self.edit_target.text(), suffix)
        existing = sum(target.exists() for target in targets)
        if existing and not self.confirm_overwrite(existing):
            return

        self.failed = 0
        self.text_errors.clear()
        self.text_errors.hide()
        self.progress_bar.setRange(0, len(self.photos))
        self.progress_bar.setValue(0)
        self.progress_bar.show()
        self.label_status.setText("Checking the size of the photos...")
        self.btn_start.setText("Stop")
        self.set_choices_enabled(False)

        self.worker_thread = QThread()
        self.worker = BatchWorker(self.build, self.photos, targets, self.settings)
        self.worker.moveToThread(self.worker_thread)
        self.worker_thread.started.connect(self.worker.measure)
        self.worker.measured.connect(self.on_measured)
        self.size_accepted.connect(self.worker.run)
        self.worker.progress.connect(self.on_progress)
        self.worker.finished.connect(self.on_finished)
        self.worker_thread.start()

    def set_choices_enabled(self, enabled: bool) -> None:
        for widget in (*self.folder_buttons, self.combo_format):
            widget.setEnabled(enabled)

    def on_measured(self, size: int):
        if not self.worker_thread:  # Closed in the meantime
            return
        if self.worker.stopped or (
            size > LARGE_STL_BYTES and not confirm_large_file(self, size)
        ):
            self.on_finished()
            return
        self.label_status.setText(f"Converting {self.photos[0].name}...")
        self.size_accepted.emit()

    def on_progress(self, done: int, error: str):
        self.progress_bar.setValue(done)
        if error:
            self.failed += 1
            self.text_errors.appendPlainText(f"{self.photos[done - 1].name}: {error}")
            self.text_errors.show()
        if done < len(self.photos) and not self.worker.stopped:
            self.label_status.setText(f"Converting {self.photos[done].name}...")

    def on_finished(self):
        self.end_thread()
        done = self.progress_bar.value()
        text = f"Models saved: {done - self.failed}"
        if self.failed:
            text += f". Photos that failed: {self.failed}"
        if done < len(self.photos):
            text += f". Not converted: {len(self.photos) - done}"
        self.label_status.setText(text)
        self.btn_start.setText("Convert")
        self.btn_start.setEnabled(True)
        self.set_choices_enabled(True)

    def end_thread(self):
        if self.worker_thread:
            self.worker_thread.quit()
            self.worker_thread.wait()
            self.worker_thread = None

    def done(self, result: int):
        # Reached by the Close button, the window frame and the Escape key.
        if self.worker_thread:
            self.worker.stopped = True
            self.end_thread()
        super().done(result)
