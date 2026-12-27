# Cursor Studio — 마우스 커서 스타일 스튜디오

[![Apple Silicon용 Mac 앱](assets/download-mac-arm64.svg)](https://github.com/gisbi-kim/cursor-studio/releases/download/v1.1.0/CursorStudio-macOS-arm64.zip)
[![Intel용 Mac 앱](assets/download-mac-x86_64.svg)](https://github.com/gisbi-kim/cursor-studio/releases/download/v1.1.0/CursorStudio-macOS-x86_64.zip)
[![Windows x64용 CursorStudio.exe 다운로드](assets/download-windows.svg)](https://github.com/gisbi-kim/cursor-studio/releases/download/v1.1.0/CursorStudio.exe)

[v1.1.0 릴리스 노트와 SHA-256](https://github.com/gisbi-kim/cursor-studio/releases/tag/v1.1.0) · [Ubuntu 설치 방법](#ubuntu-설치-및-실행)

macOS, Windows, Ubuntu / GNOME에서 **마우스 커서의 모양, 색상, 크기, 모션**을 편집하고 저장한 스타일을 시스템에 적용하는 데스크톱 앱입니다. 세 버전은 프리셋 11종과 Python + Cairo 렌더러를 공유합니다.

| 환경 | 화면 | 커서 형식 | 복원 대상 |
| --- | --- | --- | --- |
| [macOS](#macos) | PySide6 | Retina 1×·2×, Mousecape 테마 내보내기 | 적용 전 백업한 포인터 |
| [Windows](#windows) | PySide6 | 정적 `.cur`, 애니메이션 `.ani` | 처음 적용하기 직전의 사용자 설정 |
| [Ubuntu / GNOME](#ubuntu) | GTK4 / Libadwaita | 멀티사이즈 Xcursor | Yaru 24px |

## macOS

1. Apple 메뉴의 **이 Mac에 관하여**에서 칩을 확인하세요. M 시리즈는 [Apple Silicon용](https://github.com/gisbi-kim/cursor-studio/releases/download/v1.1.0/CursorStudio-macOS-arm64.zip), Intel 프로세서는 [Intel용](https://github.com/gisbi-kim/cursor-studio/releases/download/v1.1.0/CursorStudio-macOS-x86_64.zip)을 받으세요.
2. ZIP 압축을 풀고 **Cursor Studio.app**을 **응용 프로그램** 폴더로 옮긴 뒤 실행하세요. Python이나 Mousecape를 따로 설치할 필요가 없습니다.
3. 프리셋을 선택하고 모양, 크기(pt), 색상, 모션을 조절하세요. 오른쪽 점선 영역에서 테스트한 뒤 **시스템에 적용**을 누르세요.

[macOS 15의 Apple Silicon과 Intel 환경에서 앱 실행과 커서 적용·복원을 검증했습니다](https://github.com/gisbi-kim/cursor-studio/actions/runs/52082375906). 앱은 임시 서명으로 제공하며 Apple Developer ID 서명과 공증은 받지 않았습니다. 실행이 제한되면 [Apple의 앱 열기 안내](https://support.apple.com/ko-kr/102445)를 참고하세요.

**시스템에 적용**은 macOS 비공개 API를 사용하므로 운영체제 버전과 앱에 따라 일부 커서만 바뀔 수 있습니다. 기본 화살표를 백업할 수 없으면 적용을 중단합니다. 기본·손가락·텍스트·진행 중·십자·이동·금지 7종을 지원합니다. macOS의 무지개 대기 커서는 원래대로 복원되지 않는 경우가 있어 적용과 내보내기에서 제외합니다. **이전 설정 복원**으로 원래 커서를 돌려놓을 수 있습니다.

[기본 프리셋 11종의 .cape 파일](https://github.com/gisbi-kim/cursor-studio/releases/download/v1.1.0/CursorStudio-Mousecape-Presets.zip)도 제공합니다. 시스템 적용이 지원되지 않는 경우에도 **테마 내보내기 (.cape)**로 [Mousecape](https://github.com/alexzielenski/Mousecape)용 파일을 만들 수 있습니다.

스타일과 복원 데이터는 사용자 홈의 `Library/Application Support/Cursor Studio`에 저장됩니다. 로그인 시 자동 적용을 켜면 사용자 LaunchAgents 폴더에 `dev.gskim.cursorstudio.restore.plist`를 등록해 마지막으로 적용한 테마를 불러옵니다. 앱 삭제 전에 옵션을 끄고 이전 설정을 복원하세요.

### Mac에서 소스 빌드

Xcode Command Line Tools, Homebrew, Python 3.13이 설치된 Mac에서 저장소 루트를 열고 실행하세요.

```bash
brew install cairo pkgconf
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-macos.txt
bash macos/build.sh
open "dist/Cursor Studio.app"
```

## Windows

[CursorStudio.exe 다운로드](https://github.com/gisbi-kim/cursor-studio/releases/download/v1.1.0/CursorStudio.exe) 후 파일을 더블클릭하세요. Python이나 별도 설치 프로그램은 필요 없습니다. Windows 11 x64에서 검증했으며 실행 파일에는 코드 서명이 없습니다.

![Windows 편집 화면](assets/windows-preview.png)

1. 왼쪽에서 스타일을 고르세요. 원본을 유지하려면 **복제**를 먼저 누르세요. 편집 내용은 자동 저장됩니다.
2. 커서 상태를 고르고 오른쪽 점선 영역에서 테스트하세요. 앱을 열거나 편집할 때는 시스템 포인터가 그대로 유지됩니다.
3. **시스템에 적용**을 누르면 Windows가 커서 파일 8개를 모두 읽을 수 있는지 확인한 후 현재 사용자의 포인터 8종을 변경합니다. 창 크기 조절 등 다른 포인터는 유지합니다.
4. 재부팅 후에도 같은 크기를 쓰려면 왼쪽 아래 **로그인할 때 커서 크기 유지**를 켜세요. 이 옵션은 처음에는 꺼져 있습니다.
5. **이전 설정 복원**을 누르면 처음 적용하기 전의 설정으로 돌아가고 로그인 시 자동 복원도 해제됩니다. 복원 후 다시 적용하면 새 백업을 만듭니다.

스타일과 커서 파일, 복원용 `previous.json`은 로컬 `%LOCALAPPDATA%\CursorStudio`에만 저장합니다. 백업에는 기존 커서 파일의 경로와 레지스트리 값 형식이 들어 있습니다. 기존 커서 파일은 보관하고, 앱 데이터 폴더를 지우기 전에 먼저 복원하세요.

**크기 변경**은 24·32·40·48·64px 중 하나를 고른 뒤 **시스템에 적용**을 누르세요. 선택한 값은 투명 여백을 포함한 커서 이미지 한 변의 픽셀 수입니다. Windows 접근성 설정은 그대로 유지합니다. 애니메이션 간격은 1/60초 단위로 반올림합니다. 자체 포인터를 사용하는 앱은 시스템 설정을 따르지 않을 수 있습니다.

### 재부팅 후 크기 유지

옵션을 켜면 현재 사용자의 Windows 시작 앱에 Cursor Studio를 등록합니다. 로그인하면 마지막으로 적용한 커서 파일을 원래 크기로 불러오고 편집 창을 열지 않은 채 종료합니다. 이후 편집만 한 내용은 반영하지 않습니다. 다른 포인터로 바꿨거나 커서 파일이 누락되면 자동 복원을 건너뜁니다.

실행 파일은 계속 사용할 폴더에 저장해 두세요. 파일을 옮겼다면 새 위치에서 옵션을 껐다가 다시 켜세요. 옵션을 끄면 시작 앱 등록만 해제되고 현재 포인터는 유지됩니다.

### Windows 소스 실행과 빌드

Python 3.13 x64에서 검증했습니다. [run-windows.bat](run-windows.bat)은 첫 실행 시 인터넷을 통해 `.venv`에 [필요한 패키지](requirements-windows.txt)를 설치합니다.

```powershell
git clone https://github.com/gisbi-kim/cursor-studio.git
cd cursor-studio
.\run-windows.bat
```

첫 실행 후 저장소 폴더에서 아래 명령을 사용합니다. 테스트는 Windows가 불러온 비트맵의 크기와 클릭 위치를 검사합니다. 임시 레지스트리 키에서 적용과 복원을 검증하고 실제 시스템 포인터 변경 호출은 모의 처리합니다. 빌드 결과는 `dist\CursorStudio.exe`입니다.

```powershell
.\.venv\Scripts\python.exe -m unittest -v test_windows
.\.venv\Scripts\python.exe -m pip install pyinstaller==6.22.3
.\.venv\Scripts\python.exe -m PyInstaller --onefile --windowed --name CursorStudio windows_app.py
```

---

## Ubuntu

GNOME(Wayland & XWayland)에서 외부 커서 빌드 도구 없이 Xcursor 테마를 만들고 `gsettings`로 적용합니다.

![Cursor Studio 앱 화면](assets/app-preview.png)

- **왼쪽 사이드바**: 저장된 스타일 목록(미니 썸네일 + 현재 적용중 배지), `+ 새 스타일` / `복제` / `삭제`
- **상단 라이브 프리뷰**: 2.5x 확대 & 1:1 실제 크기 비교, 마우스 오버 테스트, 상태별 전환(기본/손가락/텍스트/로딩/십자/이동), 다크·라이트·체크 배경 전환
- **하단 에디터**: 이름, 모양(10종), 크기(24~64px), 메인/그라데이션/테두리/글로우 색상, 빠른 팔레트, 테두리 두께, 글로우 강도, 그림자, 모션(6종) & 속도
- **헤더바**: `시스템에 적용`(원클릭 Xcursor 테마 빌드 & 즉시 적용) / `기본 복원`(Ubuntu 기본 `Yaru` 24px 복원)

---

## 기본 제공 프리셋 11종 한눈에 보기

![기본 제공 프리셋 11종 갤러리](assets/styles-gallery.png)

| 미리보기 | 스타일 이름 | 모양 | 크기 | 주요 색상 & 효과 | 모션 |
| :---: | :--- | :---: | :---: | :--- | :---: |
| <img src="assets/thumbs/neon-cyber.png" width="44" alt="네온 사이버"/> | **네온 사이버 (Neon Cyber)** | `cyber` | 32px | 다크 네이비 그라데이션 + 시안 네온 테두리 & 강한 글로우 | 숨쉬기 펄스 |
| <img src="assets/thumbs/pastel-sakura.png" width="44" alt="파스텔 사쿠라"/> | **파스텔 사쿠라 (Sakura)** | `rounded` | 32px | 파스텔 핑크 그라데이션 + 화이트 테두리 | 궤도 스파클 |
| <img src="assets/thumbs/rainbow-prism.png" width="44" alt="레인보우 프리즘"/> | **레인보우 프리즘 (Rainbow)** | `modern` | 32px | 화이트 테두리 + 실시간 무지개 색상 순환 | 레인보우 컬러 |
| <img src="assets/thumbs/golden-star.png" width="44" alt="골든 스타"/> | **골든 스타 (Golden Star)** | `star` | 40px | 골드~앰버 그라데이션 + 광택 하이라이트 | 네온 반짝임 |
| <img src="assets/thumbs/minimal-obsidian.png" width="44" alt="미니멀 옵시디언"/> | **미니멀 옵시디언 (Minimal)** | `minimal` | 32px | 매트 블랙 + 화이트 테두리 + 에메랄드 코어 도트 | 부드러운 부유 |
| <img src="assets/thumbs/retro-pixel.png" width="44" alt="레트로 픽셀"/> | **레트로 픽셀 (8-Bit)** | `pixel` | 32px | 클래식 8비트 그린 도트 감성 (그림자 없음) | 정적 |
| <img src="assets/thumbs/emerald-crystal.png" width="44" alt="에메랄드 크리스탈"/> | **에메랄드 크리스탈 (Crystal)** | `diamond` | 32px | 다면체 보석 컷팅 라인 + 에메랄드 글로우 | 네온 반짝임 |
| <img src="assets/thumbs/lovely-heart.png" width="44" alt="러블리 하트"/> | **러블리 하트 (Heart)** | `heart` | 32px | 로즈 핑크 그라데이션 하트 포인터 + 화이트 테두리 | 숨쉬기 펄스 |
| <img src="assets/thumbs/fantasy-sword.png" width="44" alt="판타지 블레이드"/> | **판타지 블레이드 (Sword)** | `sword` | 40px | 스틸 검신 + 시안 마력 오라 라인 | 네온 반짝임 (빠르게) |
| <img src="assets/thumbs/ocean-wave.png" width="44" alt="오션 웨이브"/> | **오션 웨이브 (Ocean)** | `rounded` | 32px | 시안~딥블루 오션 그라데이션 | 부드러운 부유 (느리게) |
| <img src="assets/thumbs/lavender-aurora.png" width="44" alt="라벤더 오로라"/> | **라벤더 오로라 (Aurora)** | `cyber` | 32px | 라벤더~인디고 오로라 그라데이션 + 마젠타 궤도 빛 | 궤도 스파클 |

---

## 모션 애니메이션 (실제 바탕화면 적용)

선택한 모션은 Windows에서 ANI, Ubuntu에서 멀티프레임 Xcursor로 저장합니다. 속도는 느리게, 보통, 빠르게 중에서 고를 수 있습니다.

![모션 애니메이션 6종 데모](assets/motions-demo.gif)

---

## 커서 모양 10종 & 상태별 커서 자동 생성

기본 화살표 모양 10종 중 원하는 실루엣을 선택할 수 있으며, 테마 적용 시 **기본 · 손가락(링크) · 텍스트(I-beam) · 로딩(스피너) · 진행중 · 십자 · 이동 · 금지** 커서까지 스타일에 맞춰 자동으로 함께 생성됩니다.

![지원 커서 모양 10종](assets/shapes-showcase.png)

![상태별 커서 자동 생성](assets/roles-showcase.png)

---

## Ubuntu 요구 사항

Ubuntu (GNOME) 기본 Python 환경으로 동작합니다:
- Python 3
- GTK 4 & Libadwaita (`python3-gi`, `gir1.2-gtk-4.0`, `gir1.2-adw-1`)
- Cairo (`python3-cairo`)

필요 시 설치:
```bash
sudo apt install python3-gi python3-cairo gir1.2-gtk-4.0 gir1.2-adw-1
```

## Ubuntu 설치 및 실행

```bash
git clone https://github.com/gisbi-kim/cursor-studio.git
cd cursor-studio
./install.sh
./run.sh
```

`./install.sh`를 실행하면 Ubuntu 앱 메뉴(런처)에 **Cursor Studio**가 등록됩니다.

## 버전 이력

- [v1.1.0](https://github.com/gisbi-kim/cursor-studio/releases/tag/v1.1.0)에서 Apple Silicon과 Intel용 macOS 앱, Retina 커서, 로그인 시 자동 적용, .cape 내보내기를 추가했습니다. Windows와 Mac이 Qt 편집기를 공유합니다.

- [v1.0.2](https://github.com/gisbi-kim/cursor-studio/releases/tag/v1.0.2)에서 Windows 로그인 시 마지막으로 적용한 커서 크기를 자동으로 복원하는 옵션을 추가했습니다.

- [v1.0.1](https://github.com/gisbi-kim/cursor-studio/releases/tag/v1.0.1)에서 Windows가 선택한 크기를 기본 크기로 바꾸던 문제를 수정했습니다. 정적·애니메이션 포인터 8종에 파일의 원래 크기를 적용하며 1:1 미리보기에 화면 배율을 반영합니다.

- [v1.0.0](https://github.com/gisbi-kim/cursor-studio/releases/tag/v1.0.0)에서 Windows용 편집기, CUR·ANI 생성, 사용자별 설정 복원과 단일 실행 파일을 추가했습니다. Ubuntu는 기존 소스 실행 방식을 유지합니다.
- [초기 Ubuntu 버전](https://github.com/gisbi-kim/cursor-studio/tree/42697f27d7358e365768a91563878317fd1bfce4)은 GNOME용 GTK 편집기와 Xcursor 테마를 제공합니다.

## 프로젝트 구조

- `app.py` — GTK4 / Libadwaita 데스크톱 UI 및 실시간 프리뷰 캔버스
- `studio_app.py` / `qt_frame.py` — macOS와 Windows의 공통 편집 화면과 미리보기
- `macos_cursor.py` / `macos/cursor-helper.m` — Mac 테마 내보내기, 커서 적용과 복원
- `windows_app.py` / `windows_cursor.py` — Windows 편집 화면, CUR·ANI 생성, 적용 및 복원
- `models.py` — 공유 프리셋, 팔레트, 모션 속도, JSON 저장소 (Ubuntu 기본 경로는 `~/.config/cursor-studio/styles.json`)
- `renderer.py` — Cairo 벡터 커서 & 모션 프레임 렌더러
- `xcursor.py` — 순수 Python Xcursor(`Xcur`) 바이너리 생성기 및 GNOME 테마 적용기
- `generate_assets.py` — README용 스크린샷, 스타일 갤러리, 모션 GIF 자동 생성 스크립트
- `install.sh` / `run.sh` — 런처 등록 및 실행 스크립트
