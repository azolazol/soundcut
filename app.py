import json
import os
import re
import shutil
import subprocess
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent
FORMATS = {"mp3": "audio/mpeg", "m4a": "audio/mp4", "wav": "audio/wav"}
SLOTS = BoundedSemaphore(2)


def video_id(value):
    url = urlsplit(value.strip())
    if url.scheme not in ("http", "https"):
        raise ValueError
    candidate = ""
    if url.netloc == "youtu.be":
        candidate = url.path.removeprefix("/")
    elif url.netloc in ("youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"):
        if url.path == "/watch":
            candidate = parse_qs(url.query).get("v", [""])[0]
        elif url.path.startswith(("/shorts/", "/live/", "/embed/")):
            candidate = url.path.split("/")[2]
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", candidate):
        raise ValueError
    return candidate


def convert(ident, fmt, folder):
    command = [
        sys.executable, "-m", "yt_dlp", "--ignore-config", "--no-playlist",
        "--socket-timeout", "15", "--retries", "1",
        "--js-runtimes", "node",
        "--match-filters", "!is_live & duration <= 1800",
        "-f", "bestaudio/best", "-x", "--audio-format", fmt,
        "-o", str(Path(folder) / ("audio-" + ident + ".%(ext)s")),
        "--", "https://www.youtube.com/watch?v=" + ident,
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=180)
    file = Path(folder) / f"audio-{ident}.{fmt}"
    if result.returncode or not file.is_file():
        detail = (result.stderr + result.stdout).lower()
        if "tunnel connection failed: 403" in detail:
            return None, "이 Cloud 환경에서 YouTube 접속이 차단되었습니다. 영상 파일을 선택해 추출할 수 있습니다."
        if "sign in" in detail or "bot" in detail:
            return None, "YouTube에서 이 서버의 요청에 로그인을 요구했습니다."
        if "does not pass filter" in detail:
            return None, "라이브 방송이나 30분을 초과하는 영상은 처리할 수 없습니다."
        return None, "영상의 오디오를 가져오지 못했습니다. 공개 영상 링크인지 확인해 주세요."
    return file, None


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT / "public", **kwargs)

    def error_json(self, status, message):
        body = json.dumps({"error": message}, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def upload(self, size, fmt, folder):
        source = Path(folder) / "video"
        with source.open("wb") as output:
            remaining = size
            while remaining:
                chunk = self.rfile.read(min(remaining, 65536))
                if not chunk:
                    return None, "영상 파일 업로드가 중단되었습니다."
                output.write(chunk)
                remaining -= len(chunk)
        target = Path(folder) / f"audio.{fmt}"
        result = subprocess.run(
            ["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(source),
             "-map", "0:a:0", "-t", "1800", str(target)],
            capture_output=True, timeout=180,
        )
        if result.returncode or not target.is_file():
            return None, "파일을 읽을 수 없거나 오디오 트랙이 없습니다."
        return target, None

    def do_POST(self):
        route = urlsplit(self.path)
        upload = route.path == "/api/upload"
        if not upload and route.path != "/api/extract":
            return self.error_json(404, "요청 경로를 찾을 수 없습니다.")
        try:
            size = int(self.headers.get("Content-Length", 0))
            if upload:
                if not 0 < size <= 100 * 1024 * 1024:
                    return self.error_json(413, "100MB 이하의 영상 파일을 선택해 주세요.")
                fmt = parse_qs(route.query).get("format", [""])[0]
            else:
                if not 0 < size <= 8192:
                    raise ValueError
                data = json.loads(self.rfile.read(size))
                ident = video_id(data["url"])
                fmt = data["format"]
            if fmt not in FORMATS:
                raise ValueError
        except (ValueError, TypeError, KeyError, AttributeError):
            return self.error_json(400, "올바른 YouTube 영상 링크와 파일 형식을 입력해 주세요.")
        if not SLOTS.acquire(blocking=False):
            return self.error_json(503, "다른 오디오를 추출 중입니다. 잠시 후 다시 시도해 주세요.")
        try:
            with TemporaryDirectory() as folder:
                try:
                    if upload:
                        file, error = self.upload(size, fmt, folder)
                    else:
                        file, error = convert(ident, fmt, folder)
                except subprocess.TimeoutExpired:
                    return self.error_json(504, "추출 시간이 초과되었습니다. 더 짧은 영상으로 시도해 주세요.")
                if error:
                    return self.error_json(422, error)
                self.send_response(200)
                self.send_header("Content-Type", FORMATS[fmt])
                self.send_header("Content-Length", str(file.stat().st_size))
                self.send_header("Content-Disposition", f'attachment; filename="{file.name}"')
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                with file.open("rb") as audio:
                    shutil.copyfileobj(audio, self.wfile)
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            SLOTS.release()


if __name__ == "__main__":
    if not shutil.which("ffmpeg"):
        sys.exit("FFmpeg is required.")
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "3000"))), Handler).serve_forever()
