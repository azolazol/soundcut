# soundcut
soundcut from youtube

유튜브 링크 또는 영상 파일에서 오디오를 추출하고 MP3, M4A, WAV로 저장합니다.

## 실행

Python 3.10 이상, FFmpeg, Node.js 22 이상이 필요합니다. Python 가상환경을 활성화한 후 아래 명령을 실행하세요.

```sh
python -m pip install -r requirements.txt
python app.py
```

브라우저에서 http://localhost:3000 을 여세요. 유튜브 링크 추출은 서버에서 YouTube에 접속할 수 있어야 합니다. 파일 추출은 인터넷 연결 없이 사용할 수 있으며 최대 100MB의 영상에서 처음 30분을 처리합니다.

## GitHub Codespaces에서 실행

1. GitHub 저장소에서 **Code → Codespaces → Create codespace**를 선택하세요.
2. 환경 설치가 끝나면 **Ports** 탭의 **Soundcut (3000)**에서 브라우저로 여세요. 앱은 Codespace가 시작될 때 자동으로 실행됩니다.
3. 브라우저에서 YouTube 링크를 입력하거나 영상 파일을 선택하세요. 링크 추출은 Codespace에서 YouTube 요청과 오디오 다운로드가 허용될 때 동작합니다. Codespace가 중지되면 앱도 중지됩니다.
