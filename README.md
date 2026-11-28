# 📈 마켓 캘린더 (나만의 증시 캘린더)

## 구성
| 파일 | 역할 |
|---|---|
| `index.html` (= `app/index.html`) | 앱 화면 전체. 휴대폰 브라우저로 열거나 WebView APK의 `assets/index.html`로 사용 |
| `updater/update_data.py` | 시세(yfinance)·실적일·뉴스(Google News RSS)를 모아 `data/data.json` 생성 |
| `updater/config.json` | 관심 종목·뉴스 검색어 목록 (여기만 고치면 종목 추가/삭제) |
| `updater/static_events.json` | 직접 추가할 일정·실적일 |
| `.github/workflows/update.yml` | 하루 3번(07:10·16:10·22:10 KST) 자동 실행 |

## 자동 갱신 연결 (처음 한 번, 10분)
1. GitHub에서 새 저장소 `market-calendar` 만들기 (Public) → 이 폴더 내용 전부 업로드
2. 저장소 Settings › Actions › General › Workflow permissions → **Read and write** 저장
3. Actions 탭 › "마켓 데이터 갱신" › **Run workflow** (첫 데이터 생성, 1~2분)
4. Settings › Pages › Source: `Deploy from a branch`, Branch: `main` / `(root)` 저장
5. 앱 ⚙︎ 설정 › 데이터 주소에 `https://아이디.github.io/market-calendar/data/data.json` 입력
   - 덤: `https://아이디.github.io/market-calendar/` 를 휴대폰 Chrome에서 열고 "홈 화면에 추가"하면 APK 없이도 앱처럼 사용 가능

## 자동 계산 규칙
- 국내 만기: 매월 둘째 목요일(3·6·9·12월 = 선물·옵션 동시만기), KRX 휴장이면 직전 거래일
- 미국 만기: 매월 셋째 금요일(분기월 = 쿼드러플 위칭), NYSE 휴장이면 직전 거래일
- KRX 휴장: 양력 공휴일 + 설·추석·부처님오신날(음력, Intl 계산) + 대체공휴일 + 근로자의 날 + 12/31
- NYSE 휴장: 신정·MLK·대통령의 날·성금요일·메모리얼·준틴스·독립기념일·노동절·추수감사절·크리스마스(관측일 규칙)
- 시간: 미국 ET·유럽 CET를 서머타임 반영해 한국시간으로 변환
- 확정 일정(앱 내장, 2026.11 기준): FOMC(2027 개정 일정 반영), 미국 CPI·고용보고서, 한은 금통위, ECB, BOJ(1월)

## 미구현 / 다음 후보
- 임시공휴일(선거 등)은 `EXTRA_KR_CLOSED` 또는 static_events.json에 수동 추가
- 국내 기업 실적일은 yfinance 제공 범위가 들쭉날쭉 → 잠정실적 공시일은 static_events.json에 추가 권장
- APK 패키징: 스케줄러 노하우 문서의 템플릿 APK + apktool 파이프라인 재사용
