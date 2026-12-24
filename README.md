# Cursor Studio

Ubuntu / GNOME 환경에서 나만의 마우스 커서 스타일(모양, 색상, 크기, 모션 애니메이션)을 여러 개 만들고 원클릭으로 전환·적용할 수 있는 네이티브 GTK4 / Libadwaita 데스크톱 앱입니다.

## 주요 기능

- **다중 스타일 관리**: 기본 프리셋 11종 제공, 새 스타일 생성·복제·삭제·JSON 자동 저장 (`~/.config/cursor-studio/styles.json`)
- **실시간 라이브 미리보기**: 2.5x 확대 & 1:1 실제 크기 비교, 다크/라이트/체크 배경 전환, 커서 상태(기본/손가락/텍스트/로딩/십자/이동) 확인 및 마우스 오버 테스트
- **커스터마이징**:
  - **모양 10종**: 클래식 화살표, 모던 슬릭, 둥근 큐트, 사이버 네온, 미니멀 링, 레트로 픽셀, 스타 스파클, 크리스탈 다이아, 러블리 하트, 판타지 소드
  - **크기**: `24px`, `32px`, `40px`, `48px`, `64px`
  - **색상 & 효과**: 메인 색상, 빠른 팔레트, 그라데이션, 테두리 색상/두께, 네온 글로우 강도, 그림자
  - **모션 애니메이션 6종**: 없음, 숨쉬기 펄스, 레인보우 컬러, 궤도 스파클, 부드러운 부유, 네온 반짝임 (속도 조절 지원)
- **네이티브 Xcursor 테마 생성 및 즉시 적용**:
  - 외부 툴(`xcursorgen` 등) 없이 순수 Python + Cairo로 멀티사이즈 애니메이션 Xcursor(`Xcur`) 바이너리 테마 생성
  - `gsettings`로 GNOME/Wayland에 즉시 적용 및 `기본 복원(Yaru, 24px)` 버튼 제공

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
