# 🎮 회의실 예약 전쟁 (Room War)

> 빔프로젝터·방음·임원 회피·연속 시간 같은 까다로운 조건을 모두 맞춰 회의실 A/B/C/D에 회의를 배치하는 **제약 충족 스케줄링 퍼즐 게임**.

**Play:** https://zciop.github.io/room-war/

---

## 한국어

### 무엇인가요?
사무실의 회의실 네 곳(대회의실 · 방음실 · 라운지 · 임원 옆 방)과 네 시간대(10:00 / 11:00 / 14:00 / 15:00)가 있습니다.
오늘의 회의 카드마다 다른 조건이 붙어 있어요.

- 📽 빔 필요 / 🔇 방음 필요 / 🖍 화이트보드 필요 / 🛋 캐주얼한 곳
- 🚫 임원 옆 금지 (임원 옆 방은 조용해야 해요)
- 🕑 14시 이후 / ☀️ 오전만 (10~11시)
- ↔ 같은 시간에 겹치면 안 되는 회의 쌍

카드를 누르고 칸을 누르면 배치됩니다. 조건을 만족하면 초록, 어기면 빨강으로 바로 알려 주고, 모든 회의를 조건에 맞게 놓으면 클리어!

### 특징
- **5개 스테이지** — 워밍업 3개 회의부터 최종 병기 6개 회의까지 난이도 상승
- **탭-배치 조작** — 모바일에서도 편하게 카드 탭 → 칸 탭
- **즉시 피드백** — 조건 충족/충돌 이유를 칸 안에 바로 표시
- **힌트 & 초기화** — 막히면 힌트(−60점), 처음부터 다시
- **점수·시간·별점(1~3)** — 최고 기록은 `localStorage`에 저장, 결과 한 줄 복사 지원
- **외부 의존성 0** — 단일 `index.html`, 외부 폰트·CDN·네트워크 요청 없음
- **반응형** — PC(1440×900)와 모바일(390×844) 모두 지원

### 실행
`index.html`을 브라우저에서 열면 끝입니다. 빌드 과정도 없습니다.

---

## English

**Room War** is a constraint-satisfaction scheduling puzzle. Four rooms (Big Room with projector & whiteboard, Soundproof Room, Lounge, Room Next to the Executives) and four time slots (10:00, 11:00, 14:00, 15:00) are on the board. Every meeting card carries hard constraints — projector, soundproofing, whiteboard, casual lounge, no-executive-adjacency, afternoon-only, morning-only, or "cannot overlap with X". Tap a card, tap a cell, and the cell turns green when satisfied or red with the exact reason when it conflicts. Place every meeting validly to clear the stage.

- 5 stages (3 → 6 meeting cards), instant visual validation, hint (−60 pts) & reset, score/time/1–3 star rating saved to `localStorage`, one-line result copy.
- Single-file Vanilla JS, zero external requests/fonts/CDNs, fully responsive (1440×900 and 390×844).

## Tech
- `index.html` — the whole game (HTML + CSS + Vanilla JS)
- Deployed via GitHub Pages (`.github/workflows/pages.yml`)

## License
MIT © 2026 zciop
