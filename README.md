# Cursor Studio — 마우스 커서 스타일 스튜디오

Ubuntu / GNOME(Wayland & XWayland) 환경에서 **나만의 마우스 커서 스타일(모양, 색상, 크기, 모션 애니메이션)**을 여러 개 만들고 원클릭으로 전환·적용할 수 있는 네이티브 GTK4 / Libadwaita 데스크톱 앱입니다.

외부 커서 빌드 도구(`xcursorgen` 등) 없이 **순수 Python + Cairo**로 멀티사이즈 애니메이션 Xcursor(`Xcur`) 테마를 직접 생성하고 `gsettings`로 즉시 시스템에 적용합니다.

---

## 앱 화면 미리보기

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

선택한 모션은 멀티프레임 Xcursor 파일로 내보내져 **실제 Ubuntu 바탕화면과 모든 앱 위에서도 그대로 움직입니다.** (속도: 느리게 / 보통 / 빠르게)

![모션 애니메이션 6종 데모](assets/motions-demo.gif)

---

## 커서 모양 10종 & 상태별 커서 자동 생성

기본 화살표 모양 10종 중 원하는 실루엣을 선택할 수 있으며, 테마 적용 시 **기본 · 손가락(링크) · 텍스트(I-beam) · 로딩(스피너) · 진행중 · 십자 · 이동 · 금지** 커서까지 스타일에 맞춰 자동으로 함께 생성됩니다.

![지원 커서 모양 10종](assets/shapes-showcase.png)

![상태별 커서 자동 생성](assets/roles-showcase.png)

---

## 요구 사항

Ubuntu (GNOME) 기본 Python 환경으로 동작합니다:
- Python 3
- GTK 4 & Libadwaita (`python3-gi`, `gir1.2-gtk-4.0`, `gir1.2-adw-1`)
- Cairo (`python3-cairo`)

필요 시 설치:
```bash
sudo apt install python3-gi python3-cairo gir1.2-gtk-4.0 gir1.2-adw-1
```

## 설치 및 실행

```bash
git clone https://github.com/gisbi-kim/cursor-studio.git
cd cursor-studio
./install.sh
./run.sh
```

`./install.sh`를 실행하면 Ubuntu 앱 메뉴(런처)에 **Cursor Studio**가 등록됩니다.

## 프로젝트 구조

- `app.py` — GTK4 / Libadwaita 데스크톱 UI 및 실시간 프리뷰 캔버스
- `models.py` — 스타일 데이터 모델, 프리셋 11종, JSON 저장소 (`~/.config/cursor-studio/styles.json`)
- `renderer.py` — Cairo 벡터 커서 & 모션 프레임 렌더러
- `xcursor.py` — 순수 Python Xcursor(`Xcur`) 바이너리 생성기 및 GNOME 테마 적용기
- `generate_assets.py` — README용 스크린샷, 스타일 갤러리, 모션 GIF 자동 생성 스크립트
- `install.sh` / `run.sh` — 런처 등록 및 실행 스크립트
