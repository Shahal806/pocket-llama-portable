"""Pocket Llama's local desktop client. No remote endpoint or persisted chat state."""

import hashlib
import json
import secrets
import socket
import sys
from pathlib import Path

from PySide6.QtCore import (
    QProcess,
    QProcessEnvironment,
    Qt,
    QThread,
    QTimer,
    QUrl,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QIcon,
    QKeySequence,
    QPainter,
    QPen,
    QPixmap,
    QShortcut,
    QTextCursor,
)
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkProxy, QNetworkRequest
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QStackedWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

MODEL = "qwen2.5-1.5b-instruct-q4_k_m.gguf"
DIGEST = "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"
SIZE = 1117320736
ROOT = (
    Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
)
SYSTEM = "Answer clearly and concisely. If information is missing, say so. You have no access to files or the internet."


def check_model(path):
    if path.stat().st_size != SIZE:
        raise ValueError("The model is incomplete. Extract the entire ZIP again.")
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != DIGEST:
            raise ValueError("The model checksum does not match. Replace the GGUF.")


def history_for(turns, question):
    """Bound prior context by UTF-8 bytes, retaining whole pairs only."""
    remaining = 3100 - len(SYSTEM.encode()) - len(question.encode())
    keep = []
    for pair in reversed(turns):
        remaining -= sum(len(s.encode()) for s in pair) + 64
        if remaining < 0:
            break
        keep.append(pair)
    result = [dict(role="system", content=SYSTEM)]
    for q, a in reversed(keep):
        result.extend([dict(role="user", content=q), dict(role="assistant", content=a)])
    return result + [dict(role="user", content=question)]


def parse_event(line):
    if not line.startswith(b"data:"):
        return ""
    data = line[5:].strip()
    if data == b"[DONE]":
        return None
    obj = json.loads(data)
    if "error" in obj:
        raise ValueError("The server rejected this request.")
    return obj["choices"][0]["delta"].get("content") or ""


class Verify(QThread):
    result = Signal(str)

    def run(self):
        try:
            check_model(ROOT / MODEL)
            self.result.emit("")
        except (ValueError, OSError) as exc:
            self.result.emit(str(exc))


class LocalEngine(QWidget):
    online = Signal()
    problem = Signal(str)
    token = Signal(str)
    complete = Signal()

    def __init__(self, parent):
        super().__init__(parent)
        self.hide()
        self.secret = secrets.token_hex(24)
        self.network = QNetworkAccessManager(self)
        self.network.setProxy(QNetworkProxy(QNetworkProxy.NoProxy))
        self.child = QProcess(self)
        self.child.setStandardOutputFile(QProcess.nullDevice())
        self.child.setStandardErrorFile(QProcess.nullDevice())
        self.child.errorOccurred.connect(
            lambda *_: self.failed(
                "The local server failed to start. Check the runtime folder."
            )
        )
        self.child.finished.connect(
            lambda *_: self.failed("The local server stopped. Reopen the app to retry.")
        )
        self.verify = Verify(self)
        self.verify.result.connect(self.launch)
        self.reply = None
        self.closed = False
        self.running = False

    def start(self):
        self.verify.start()

    def launch(self, error):
        if self.closed:
            return
        if error:
            self.failed(error)
            return
        server = ROOT / "runtime" / "llama-server.exe"
        if not server.is_file():
            self.failed(
                "Missing runtime/llama-server.exe. Extract the full Windows ZIP."
            )
            return
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        self.origin = f"http://127.0.0.1:{port}"
        env = QProcessEnvironment.systemEnvironment()
        for name in env.keys():
            if name.upper().startswith(("LLAMA_", "HF_")):
                env.remove(name)
        env.insert("LLAMA_API_KEY", self.secret)
        self.child.setProcessEnvironment(env)
        self.child.setWorkingDirectory(str(server.parent))
        self.running = True
        self.child.start(
            str(server),
            [
                "-m",
                str(ROOT / MODEL),
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "--no-webui",
                "--offline",
                "-c",
                "4096",
                "-np",
                "1",
                "--alias",
                "pocket",
                "--log-disable",
            ],
        )
        self.tries = 0
        QTimer.singleShot(350, self, self.poll)

    def request(self, path):
        r = QNetworkRequest(QUrl(self.origin + path))
        r.setAttribute(
            QNetworkRequest.RedirectPolicyAttribute,
            QNetworkRequest.ManualRedirectPolicy,
        )
        r.setRawHeader(b"Authorization", b"Bearer " + self.secret.encode())
        r.setRawHeader(b"Content-Type", b"application/json")
        return r

    def poll(self):
        if not self.running or self.closed:
            return
        req = self.request("/v1/models")
        req.setTransferTimeout(1500)
        check = self.network.get(req)

        def done():
            check.deleteLater()
            if self.closed or not self.running:
                return
            if check.attribute(
                QNetworkRequest.HttpStatusCodeAttribute
            ) == 200 and b"pocket" in bytes(check.readAll()):
                self.online.emit()
                return
            self.tries += 1
            if self.tries >= 180:
                self.failed("Startup timed out. Check available memory and restart.")
            else:
                QTimer.singleShot(500, self, self.poll)

        check.finished.connect(done)

    def send(self, messages):
        req = self.request("/v1/chat/completions")
        req.setTransferTimeout(120000)
        data = json.dumps(
            dict(
                model="pocket",
                messages=messages,
                stream=True,
                max_tokens=512,
                temperature=0.2,
            )
        ).encode()
        reply = self.network.post(req, data)
        self.reply = reply

        def consume():
            while self.reply is reply and reply.canReadLine():
                try:
                    fragment = parse_event(bytes(reply.readLine()))
                    if fragment is None:
                        self.reply = None
                        self.complete.emit()
                    elif fragment:
                        self.token.emit(fragment)
                except (ValueError, KeyError, IndexError, TypeError):
                    self.cancel()
                    self.problem.emit(
                        "Could not read this reply. Try a shorter question."
                    )

        def done():
            consume()
            reply.deleteLater()
            if self.reply is reply:
                self.reply = None
                self.problem.emit(
                    "Reply interrupted. Try again with a shorter message."
                )

        reply.readyRead.connect(consume)
        reply.finished.connect(done)

    def cancel(self):
        if self.reply is not None:
            previous, self.reply = self.reply, None
            previous.abort()

    def failed(self, message):
        if self.closed:
            return
        self.running = False
        self.cancel()
        self.problem.emit(message)

    def stop(self):
        self.closed = True
        self.cancel()
        if self.child.state() != QProcess.NotRunning:
            self.child.kill()
            self.child.waitForFinished(3000)
        self.verify.wait()


def mark(size=96):
    pic = QPixmap(size, size)
    pic.fill(Qt.transparent)
    p = QPainter(pic)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size / 96, size / 96)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#dcff81"))
    p.drawRoundedRect(0, 0, 96, 96, 24, 24)
    p.setPen(QPen(QColor("#172523"), 7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    for a, b, c, d in [
        (24, 31, 24, 65),
        (24, 65, 45, 76),
        (45, 76, 72, 60),
        (72, 60, 72, 25),
        (72, 25, 46, 41),
        (46, 41, 24, 31),
        (37, 22, 46, 27),
        (46, 27, 59, 19),
    ]:
        p.drawLine(a, b, c, d)
    p.end()
    return pic


def button(name, fn):
    b = QPushButton(name)
    b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(fn)
    return b


class Entry(QPlainTextEdit):
    submit = Signal()

    def keyPressEvent(self, event):
        if (
            event.key() in (Qt.Key_Enter, Qt.Key_Return)
            and not event.modifiers() & Qt.ShiftModifier
        ):
            self.submit.emit()
        else:
            super().keyPressEvent(event)


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pocket Llama")
        self.setWindowIcon(QIcon(mark()))
        self.setMinimumSize(380, 460)
        self.resize(510, 660)
        self.available = False
        self.busy = False
        self.turns = []
        self.engine = LocalEngine(self)
        self.engine.problem.connect(self.error)
        self.engine.online.connect(self.ready)
        self.engine.token.connect(self.append_answer)
        self.engine.complete.connect(self.finish)
        body = QWidget()
        self.setCentralWidget(body)
        layout = QVBoxLayout(body)
        layout.setContentsMargins(19, 18, 19, 16)
        layout.setSpacing(12)
        top = QHBoxLayout()
        logo = QLabel()
        logo.setPixmap(mark(32))
        top.addWidget(logo)
        top.addSpacing(5)
        title = QLabel("Pocket Llama")
        title.setObjectName("title")
        top.addWidget(title)
        top.addStretch()
        self.new = button("New", self.clear_chat)
        self.save = button("Save", self.export)
        top.addWidget(self.new)
        top.addWidget(self.save)
        layout.addLayout(top)
        self.pages = QStackedWidget()
        welcome = QWidget()
        intro = QVBoxLayout(welcome)
        intro.setContentsMargins(6, 4, 6, 4)
        intro.addStretch()
        sub = QLabel("QWEN 2.5    /    1.5B     •     Q4_K_M")
        sub.setObjectName("sub")
        intro.addWidget(sub)
        greeting = QLabel("Start with a draft")
        greeting.setWordWrap(True)
        greeting.setObjectName("headline")
        intro.addWidget(greeting)
        intro.addSpacing(12)
        for label, prompt in [
            (
                "Summarize a passage",
                "Summarize the following passage in three bullet points. Use only the passage.\n\n",
            ),
            (
                "Rewrite a draft",
                "Rewrite the following text in plain language. Preserve all facts.\n\n",
            ),
            (
                "Check a calculation",
                "Check the calculation below. Show each step and explain any error.\n\n",
            ),
        ]:
            b = button(label + "     ↘", lambda _, s=prompt: self.compose(s))
            b.setObjectName("starter")
            intro.addWidget(b)
        intro.addStretch()
        self.pages.addWidget(welcome)
        self.chat = QTextEdit()
        self.chat.setReadOnly(True)
        self.chat.setAccessibleName("Conversation")
        self.pages.addWidget(self.chat)
        layout.addWidget(self.pages, 1)
        self.entry = Entry()
        self.entry.setPlaceholderText("Message  ·  Shift + Enter for a new line")
        self.entry.setAccessibleName("Message")
        self.entry.setFixedHeight(84)
        self.entry.submit.connect(self.submit)
        self.entry.textChanged.connect(self.refresh)
        layout.addWidget(self.entry)
        foot = QHBoxLayout()
        self.status = QLabel("Checking model…")
        self.status.setWordWrap(True)
        self.status.setObjectName("status")
        foot.addWidget(self.status, 1)
        self.send = button("Send   ↑", self.action)
        self.send.setObjectName("send")
        foot.addWidget(self.send)
        layout.addLayout(foot)
        for key, fn in [
            ("Ctrl+N", self.clear_chat),
            ("Ctrl+S", self.export),
            ("Escape", self.cancel),
        ]:
            QShortcut(QKeySequence(key), self).activated.connect(fn)
        self.refresh()
        self.entry.setFocus()

    def compose(self, prompt):
        if not self.entry.toPlainText():
            self.entry.setPlainText(prompt)
            self.entry.moveCursor(QTextCursor.End)
        self.entry.setFocus()

    def refresh(self):
        text = self.entry.toPlainText().strip()
        too_long = len(text.encode()) > 2700
        self.send.setEnabled(
            self.busy or (self.available and bool(text) and not too_long)
        )
        self.new.setEnabled(not self.busy and bool(self.turns or text))
        self.save.setEnabled(not self.busy and bool(self.turns))
        if self.available and not self.busy:
            self.status.setText(
                "Shorten message to 2,700 UTF-8 bytes."
                if too_long
                else "●   Local   /   Qwen2.5  1.5B"
            )

    def ready(self):
        self.available = True
        self.refresh()

    def action(self):
        if self.busy:
            self.cancel()
        else:
            self.submit()

    def submit(self):
        if self.busy or not self.send.isEnabled():
            return
        self.begin()
        self.engine.send(history_for(self.turns, self.question))

    def write(self, text, color, size=15, weight=400):
        c = self.chat.textCursor()
        c.movePosition(QTextCursor.End)
        f = c.charFormat()
        f.setForeground(QColor(color))
        f.setFontWeight(weight)
        f.setFontPointSize(size * 0.75)
        c.insertText(text, f)
        self.chat.setTextCursor(c)
        self.chat.ensureCursorVisible()

    def begin(self):
        self.busy = True
        self.question = self.entry.toPlainText().strip()
        self.answer = ""
        self.pages.setCurrentIndex(1)
        self.write(("\n\n" if self.turns else "") + "YOU\n", "#bdcabf", 12, 600)
        self.write(self.question + "\n\n", "#fbfbf2")
        self.write("POCKET LLAMA\n", "#dcff81", 12, 600)
        self.entry.clear()
        self.entry.setReadOnly(True)
        self.status.setText("Generating locally…")
        self.send.setText("Stop   ■")
        self.refresh()

    def append_answer(self, text):
        self.answer += text
        self.write(text, "#edf1eb")

    def finish(self):
        if not self.busy:
            return
        if self.answer.strip():
            self.turns.append((self.question, self.answer))
        else:
            self.entry.setPlainText(self.question)
            self.redraw()
        self.busy = False
        self.entry.setReadOnly(False)
        self.entry.setFocus()
        self.send.setText("Send   ↑")
        self.refresh()

    def redraw(self):
        self.chat.clear()
        self.pages.setCurrentIndex(int(bool(self.turns)))
        for i, (q, a) in enumerate(self.turns):
            self.write(("\n\n" if i else "") + "YOU\n", "#bdcabf", 12, 600)
            self.write(q + "\n\n", "#fbfbf2")
            self.write("POCKET LLAMA\n", "#dcff81", 12, 600)
            self.write(a, "#edf1eb")

    def cancel(self):
        if self.busy:
            self.engine.cancel()
            self.finish()
            self.status.setText("Stopped")

    def error(self, text):
        self.available = self.engine.running
        self.finish()
        self.refresh()
        self.status.setText(text)

    def clear_chat(self):
        if self.busy:
            return
        self.turns.clear()
        self.question = self.answer = ""
        self.entry.clear()
        self.redraw()
        self.refresh()
        self.entry.setFocus()

    def transcript(self):
        return "\n\n".join(f"You\n{q}\n\nPocket Llama\n{a}" for q, a in self.turns)

    def export(self):
        if not self.turns or self.busy:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Save conversation", "Conversation.txt", "Text (*.txt)"
        )
        if path:
            try:
                Path(path).write_text(self.transcript(), encoding="utf8")
            except OSError as exc:
                QMessageBox.warning(self, "Pocket Llama", str(exc))

    def closeEvent(self, e):
        self.engine.stop()
        e.accept()


def application():
    app = QApplication.instance() or QApplication([])
    app.setStyle("Fusion")
    app.setApplicationName("Pocket Llama")
    f = QFont()
    f.setFamilies(["Segoe UI", "Noto Sans", "DejaVu Sans"])
    f.setPixelSize(14)
    app.setFont(f)
    app.setStyleSheet("""
        QWidget { background:#142220;color:#f2f5ef;selection-background-color:#4d7257; }
        QLabel#title {font-size:18px;font-weight:600;}
        QLabel#sub {color:#dcff81;font-size:11px;font-weight:600;letter-spacing:1px;}
        QLabel#headline {font-size:29px;font-weight:600;}
        QLabel#status {color:#c1d1c6;font-size:12px;}
        QPushButton {background:#253734;padding:8px 12px;border:1px solid transparent;border-radius:8px;}
        QPushButton#starter {text-align:left;padding:11px 14px;border-radius:4px;background:#1d302c;border-left:3px solid #486055;}
        QPushButton#send {background:#dcff81;color:#16221d;font-weight:600;padding:10px 19px;}
        QPushButton:hover,QPushButton#starter:hover {background:#344d44;}
        QPushButton:focus, QPlainTextEdit:focus {border:1px solid #a7c36b;}
        QPushButton:disabled,QPushButton#send:disabled {background:#1e302c;color:#82948c;}
        QPlainTextEdit {background:#213632; border:1px solid #44564e;border-radius:12px;padding:10px;font-size:15px;}
        QTextEdit {border:0;padding:4px;}
        QScrollBar:vertical {width:6px;background:transparent;}
        QScrollBar::handle:vertical {background:#617f72;min-height:32px;border-radius:3px;}
        QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0;}
    """)
    return app


def main():
    app = application()
    w = Window()
    w.show()
    smoke = "--smoke" in sys.argv
    if smoke:

        def prompt():
            w.entry.setPlainText(
                "Reference: the museum code is BIRCH42. What is the museum code? Return just the code."
            )
            w.submit()

        w.engine.online.connect(prompt)
        w.engine.complete.connect(
            lambda: app.exit(0 if w.turns and "BIRCH42" in w.turns[-1][1] else 3)
        )
        w.engine.problem.connect(lambda _: app.exit(2))
        QTimer.singleShot(210000, lambda: app.exit(4))
    w.engine.start()
    result = app.exec()
    w.engine.stop()
    return result


if __name__ == "__main__":
    sys.exit(main())
