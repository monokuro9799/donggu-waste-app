# AGENTS.md — AI 작업 인수인계서

> 이 저장소를 수정하는 AI 코딩 어시스턴트용 빠른 안내서입니다.
> 기준: **v95** (커밋 `3d7694b`) · `versionCode 206` · 최종 확인 2027-01-02.
> 이 문서는 **문서 전용**이며, 아래의 줄 번호·이름은 모두 실제 파일에서 확인한 값입니다. 코드가 바뀌면 줄 번호는 달라질 수 있으니 `grep -n` 으로 다시 확인하세요.

---

## 1. 프로젝트 한눈에

- 부산 동구 **대형폐기물 수거** 현장 업무용 단독 앱 — **PWA**(GitHub Pages) + **Capacitor Android APK**.
- 프레임워크·번들러·테스트 러너 없음. 서버 코드 없음. **앱 로직 전체가 `index.html` 한 파일** (약 2.3MB · 26,286줄, HTML + CSS + JS 인라인).
- 데이터는 브라우저 `localStorage` **항목별 개별 키** (`w.*` 범일팀 / `t2.*` 초량팀) + 선택적 **Supabase** 클라우드 동기화.
- 현재 버전: `v95` · `versionCode 206` · 서비스 워커 `CACHE = 'donggu-waste-pickup-v95'`.
- 저장소는 **공개**입니다. 비밀번호·API 키·서명키·개인 전화번호·개인 메모를 절대 넣지 마세요.
- **배포 자산**은 `index.html` · `sw.js` · `manifest.json` · `version.json` · `icons/` 뿐(Pages 워크플로가 `_site` 로 복사). 나머지는 문서·빌드·테스트용입니다.
- **오프라인 우선**: 지도(`BASEMAP`·`ADDR_DICT`) · 수수료표 `FEE_TABLE`(119품목) · 배출신고서 양식이 `index.html` 안에 내장. 카카오 실시간 지도 SDK·Supabase 동기화는 선택 기능(오프라인에서도 앱은 그대로 동작).
- **화면 구조**: 메인 탭 3개(`수거 · 접수 · 정산`) · 정산 서브 탭 4개(`요약 · 송금 · 합산 · 신고서`) · 접수 서브(`일반 · 제니스 · 아파트`).
- **테스트**: `tests/test_donggu_waste_app_quickjs.py` 하나로 회귀 검증(7장).

---

## 2. 핵심 파일 맵

| 파일 | 역할 |
|---|---|
| `index.html` | 앱 전체(마크업 + CSS + JS). 16행 `<meta name="app-version" content="v95">`, 17행부터 버전별 변경 주석 블록, 4965행 `var APP_VERSION = 'v95'`, 2991행~ 스크립트 시작 |
| `sw.js` | 서비스 워커(166줄). 79행 `var CACHE = 'donggu-waste-pickup-v95'`. `index.html` 탐색 요청 network-first, 정적 자산 cache-first, Supabase·외부 origin·`version.json` 은 캐시하지 않음 |
| `version.json` | `{"version":"v95","updatedAt":"..."}` — 앱이 새 버전 확인 배너에 사용 |
| `manifest.json` | PWA 매니페스트 (standalone, portrait, 아이콘 192/512/maskable) |
| `capacitor.config.json` | `appId: com.donggu.wastepickup`, `appName: 동구 대형폐기물 수거`, `webDir: www` |
| `package.json` | Capacitor 7 의존성. 스크립트 `cap:sync` · `cap:copy` · `apk:debug` |
| `supabase/schema.sql` | 클라우드 동기화 기본 스키마 — `waste_state` (사용자 1명당 1행, `w.cfg.*`·`w.sync.*` 제외) |
| `supabase/team_share_setup.sql` | 팀 공용 `team_state` · `admin_accounts` · 승인제 · 관리자 RPC (v13) |
| `supabase/admin_setup.sql` / `admin_setup_min.sql` | 관리자 2차 비밀번호(`admin_config`, bcrypt 해시) 1회성 설정 SQL — 전체본 / 최소본 |
| `supabase/admin_user_mgmt_setup.sql` | 관리자 가입자 비밀번호 초기화 · 계정 삭제 RPC (v21) |
| `supabase/board_setup.sql` | 게시판 `board_posts` · `board_comments` · `board_reads` · `board_admins` (v30) |
| `supabase/daily_backup_setup.sql` | pg_cron 서버 일일 자동 백업 (`run_daily_backup` · 매일 08:00 KST · 14일 보관) (v54) |
| `supabase/register_device_fix.sql` | `register_device` RPC — 강제 로그아웃 기기를 새 로그인으로 해제 (v31) |
| `.github/workflows/pages.yml` | main push(경로 필터: `index.html`, `manifest.json`, `sw.js`, `icons/**`, `version.json`) → `_site` 조립 → GitHub Pages 배포 |
| `.github/workflows/build-apk.yml` | main push(위 + `package.json`, `capacitor.config.json`, `.github/scripts/**`) → `www/` 복사 → `npx cap add android` → 패치 스크립트 → keystore 복호화 → `assembleDebug` → `donggu-waste-pickup.apk` 아티팩트(90일) |
| `.github/scripts/patch_android_manifest.py` | AndroidManifest 패치 (INTERNET · tel/https/Nanum queries · intent 처리 등) |
| `.github/scripts/patch_android_icons.py` | Android 런처 아이콘을 웹앱 아이콘과 통일 |
| `.github/scripts/patch_android_gradle.py` | `versionCode = 100 + GITHUB_RUN_NUMBER`(자동 증가), `versionName = version.json`, 고정 서명키 `signingConfigs.fixed` 추가 |
| `README.md` | 약 425KB(1,623줄) 전체 변경 이력·검증 기록. 통째로 읽지 말고 필요한 절만 검색 |
| `icons/` | PWA·런처 아이콘 |
| `tests/test_donggu_waste_app_quickjs.py` | **QuickJS 회귀 테스트 하네스** (30,600여 줄). `index.html` `<script>` 를 QuickJS + DOM 스텁에서 실제로 돌려 5,309개 체크 수행. 줄 번호·문구·키 이름을 바꾸면 여기가 깨진다 |
| `tests/fixtures/*.json` | 테스트용 **합성 픽스처** 4개 — `my-current-data.json` · `import-2026-12-23.json` · `waste-backup-beomil-2026-12-23.json` · `donggu_fee_table.json`. 고객 이름·전화번호는 합성 자리표시자로 치환된 상태(실데이터 금지) |

---

## 3. 절대 깨면 안 되는 규칙 / 하위 호환

### 저장 키 · 내부 값 불변
- **화면 문구만 바꾸고 내부 키·값은 유지**한다. 예: 화면 문구 `수거취소` ↔ 내부 `w.status.<id>='missing'` (· `missing:true` · `w.statusAt.<id>`).
- 완료는 `w.done.<id>='1'`이고 완료 시 `w.status.<id>` 는 삭제. 상태 변경은 `setStatus()`(10181) 하나만 통한다.
- 예전에 `물건없음`으로 저장된 데이터도 그대로 `수거취소`로 읽혀야 한다 (v94에서 키 변경 0).
- 합산 정산의 **금아침 행** `w.combFriDay.<주 시작일>`(v92, 토큰 `fri:<주 시작일>`)과 **일반 일별** `w.combDay.<YYYY-MM-DD>`(v56)는 서로 다른 키 — 섞거나 한쪽으로 합치지 말 것. `combFriDayRecord()`(14080)가 최신 `updatedAt` 기록을 읽는다.
- 외상 수금: `w.creditPaid.<id>`(paidDay) · `w.creditPaidAt.<id>` · `w.creditLog.<날짜>` + `creditConvertToPaidDay()`(13259, v89). 수금 시 **받은 날의 일반 현금/카드 건으로 전환**되며 외상 표시는 남기지 않는다. 이 전환에서 중복 합산이 생기지 않게 할 것.
- `w.friClose.<주 시작일>`(v90, 금아침 칩 · 14830)과 `w.combFriClose.<주 시작일>`(v91, 합산 금아침 마감 · 15364)은 **별도 키**다.

### 팀 분리
- `범일팀` = `beomil` → 저장 prefix `w.` / `초량팀` = `choryang` → 저장 prefix `t2.`
- 코드는 항상 논리 키 `w.*` 만 쓰고, 저장 직전 `physKey()`(5132)가 초량팀일 때만 `t2.*` 로 바꿔 쓴다. `sGet/sSet/sDel` 경유를 지킬 것.
- `w.cfg.*`(카카오·Supabase·현재 팀·큰 글씨 등 기기 로컬 설정)와 `w.sync.*`(세션·동기화 메타)는 팀과 무관하게 **항상 `w.` 고정**, 클라우드 업로드·백업 제외.
- 다른 팀 데이터를 읽을 때는 `withTeamRead(team, fn)`(5141) **읽기 전용 오버라이드**만 사용. `TEAM_READ_OVERRIDE` 중에는 쓰기(`physKey`/`sSet`/`sDel`)가 원래 팀으로 나가는지 확인.
- 고정 아파트: 범일팀 수요일 제니스(101~108동), 초량팀 고정 아파트는 저장하지 않는 가상 메타(v43). 초량팀에는 제니스 탭이 없고 기존 `t2.zenith*` 는 보존만 한다.

### 보안 · 서명
- APK **고정 서명키**와 비밀번호는 GitHub Secrets(이름: `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`)에만 있다. 키스토어·값을 저장소에 **절대 커밋 금지** (서명이 바뀌면 기존 APK 위에 업데이트 설치 불가).
- `versionCode` 는 CI가 자동 증가(`100 + run_number`) — 손으로 고정하거나 커밋하지 말 것. 앱 표시 버전은 `version.json`/`APP_VERSION`/`meta`/`CACHE` 로 맞춘다.
- `index.html` 에 기본 내장된 지도·Supabase 공개 키를 문서·커밋 메시지·로그에 복사하지 말 것. 새 키를 하드코딩하지 말 것.

### UI · 코드 관례
- 기존 CSS 규칙은 **지우지 말고** 새 버전 블록을 뒤에 덧붙여 덮어쓴다 (v94 CSS 2615행 방식). `grid-template-columns` 를 새로 늘리는 식의 레이아웃 변경은 피한다.
- 기존 DOM id·`data-*` 훅·이벤트 위임·저장 키를 유지한다. 새 탭·필터는 `data-v94-tabs="main|sub|filter"` 고대비 규칙을 따른다.
- `supabase/` 에 SQL을 추가하기 전에 **클라이언트 로직만으로 처리 가능한지 먼저 확인**한다 (v93·v94 모두 추가 SQL 0건). SQL은 여러 번 실행해도 안전(멱등)하게 쓴다.

---

## 4. 주요 기능 위치 인덱스 (`index.html`, v94 기준)

| 영역 | 위치 · 주요 함수 |
|---|---|
| 메인탭 · 서브탭 UI/CSS | v94 고대비 CSS 2615~ · 메인탭 `#modeBar` 2697 (`수거·접수·정산`) · 정산 서브탭 `#settleSubTabs` 2869 · 제니스/아파트 서브탭 10668/10674 · 필터 훅 `#mapViewSeg` 2741, `#statusSeg` 2798, `#tagChips` 2799, `#sortSeg` 2802 |
| 수거 탭 · 목록 | `#pickupView` 2702 · 상태 필터/정렬 2798~ · 목록 `#list` 2812 · **수거취소 전용 접이식 칸** `#cancelWrap` 2815 (`#cancelCount`, `#cancelList`, 기본 open, 0건이면 hidden) · `renderSummary` 19476 · `renderList` 19643 · 수거취소 헬퍼 19614 · `renderCancelList` 19622 · `uncancelItem` 10270 · 카드 조작 위임 10269 · 같은 주소 묶음 `addrGroupKeyOf` 6108 (v82) |
| 전체화면 지도 · 하단 시트 | `#mapFull` 2882 · `openMapFull` 9524 · 카드 안 수거 체크·가격 8761 · `fsItemDoneRowHtml` 8801 · `applyPriceCommand` 8988 (v39: 유효 금액 저장 시 자동 완료) · `fsToggleMissing` 9053 · `FS_SCROLL` 8885 (같은 핀에서만 스크롤 유지) · v86 하단 시트 9551 · `fsSheetExpand` 9643 · `#payerPop` 입금자명 팝업 9215 |
| 접수 탭 | `#intakeView` 2828 · `renderIntakeList` 10737 · 제니스 `#zenithView` 2853 · 추가 아파트 `#aptView` 2861 · 아파트/고정 아파트 헬퍼 18009~ · 주소 자동완성 20265 (`acSplitBaseSuffix`, v83) · 전화·문자 집계 기점 16:20 (v46: `receivedDayOf` 17884, `kstPeriodNow` 5212) · 공휴일 `KR_HOLIDAYS` 5272 · 팀별 연차 10839 (v36) |
| 정산 탭 | `#settleView` 2867 · 서브탭 `SETTLE_SUB_TABS` 15840 (`요약·송금·합산·신고서`, 선택은 sessionStorage `w.settleSubTab`) · 요약/송금 `renderSettleTransfer` 13991 · 합산 `renderSettleCombined` 14445 · 일별 표 `combDayRowsHtml` 14297 · **금아침 행**(v92) 14032 · [`combPrevDayOf` 14231 · `combPrevUnpaidToPrev` 14561 (v93: 정규 금요일은 전주 `금아침` 저장값 우선, 없으면 전주 목요일 현재 총 미수로 폴백, `source:'friday-am'/'thursday'`) · `combLoadFromTeams` 14500 · `combSettleCalc` 14176 · 금아침 마감 `renderSettleMorning` 15106 · 두 팀 합산 카드 15232 |
| 배출신고서 | `reportRowsForDay` 16466 (수거취소·PP 제외) · 장 분할·합계 16515 · `.hwpx` 조립 16567 · `.hwp`(HWP5) 16929 · 임시저장 16070 · 저장된 신고서 목록 16136 · 성명 자동 비움(v42) · 아파트 주소 `101-1234`(v83) |
| 백업 · 복원 | 내보내기/가져오기 20640 (파일·클립보드, 범위 `all|beomil|choryang`) · 빨간 확인창·되돌리기 스냅샷 21053 · 기기 일일 백업 21184 · 서버 일일 백업 RPC 21245 · 관리자 복구 UI 21303 |
| Supabase 동기화 | 21482~ · 한글 이름→가상 이메일 21518 · 세션·메타 21533 · 로컬 쓰기 감지→디바운스 800ms upsert 21634 · REST 21692 · `team_state` 21893 · **3-way 병합** 21931 (`cloudDiff3` 21977, `cloudMerge3Way` 21992) · `cloudPush` 22528 · `initCloudSync` 22635 · 로그인 게이트 23655 |
| 팀 전환 · 라우팅 | 팀 전환 10432 (`#teamBtn`/`#teamDrop` → `setActiveTeam` 10456) · 저장 라우팅 5111 (5114~5145) |
| 기타 | 큰 글씨 모드 23903 (`applyLargeText` 23910) · 수수료표 모달 24003 · 게시판 24127 · 상단 공지 배너 24274 · 새 버전 배너 25059 · 이벤트 25148 · boot 26232 |

---

## 5. 수정 & 배포 체크리스트

0. 작업 전 `git status` 로 작업 트리가 깨끗한지 확인하고, **한 커밋에는 한 가지 변경만** 담는다(문서·테스트 커밋과 앱 변경 커밋을 섞지 않는다).
1. `index.html` 을 바꾸면 **다섯 곳을 함께** 올린다.
   - 상단 버전 주석 블록 `<!-- vXX: ... -->` (17행 아래, 기존 블록은 지우지 않고 맨 위에 추가)
   - `<meta name="app-version" content="vXX">` (16행)
   - `var APP_VERSION = 'vXX';` (4964행)
   - `sw.js` 의 `var CACHE = 'donggu-waste-pickup-vXX';` (78행)
   - `version.json` 의 `version` (+ `updatedAt`)
2. 커밋 메시지 관례: 기능 변경은 `vXX: ...`, 문서·README만 바꾸면 `docs: ...`.
3. **단일 파일을 통째로 읽지 말 것.** `grep -n`/`rg -n` 으로 심볼을 찾고 `read_file` 의 `offset`/`limit` 로 해당 줄 범위만 읽는다. `README.md` 도 425KB라 절 단위로 검색한다.
4. 새 코드는 기존 버전 블록 **뒤에 덧붙이는** 방식으로 쓰고, 기존 함수는 동작이 바뀌는 지점만 최소 수정한다.
5. **문서만 바꾸는 커밋**(이 파일·`tests/` 등)은 워크플로 경로 필터에 걸리지 않아 Pages·APK 재빌드가 일어나지 않는다. 앱 파일을 건드리면 자동으로 둘 다 돈다(푸시 후 Actions 실행 여부로 판단).
6. 푸시 후 확인:
   - Actions에서 `Deploy PWA to GitHub Pages` 와 `Build Android APK (debug)` 가 **success**
   - 라이브 `index.html` · `sw.js` · `version.json` 의 SHA-256 이 로컬과 **일치**
   - APK 아티팩트에 내장된 `www/index.html` == 로컬 == 라이브, `versionCode` 가 이번 run 번호로 증가
7. 변경 후 자체 점검: 휴대폰 폭 **390px·360px 일반 글씨 + 390px 큰 글씨**, 온라인·오프라인, **범일팀·초량팀 각각**, 그리고 기존 데이터(저장 키) 호환.
8. **커밋 전에 QuickJS 회귀 테스트를 돌린다** (아래 7장). `index.html`·`sw.js`·`README.md` 를 바꿨다면 반드시 실행.

---

## 6. 자주 하는 실수 방지 (현장 UX 원칙)

- **현장은 360~390px 휴대폰 · 야외 햇빛 · 장갑**. 큰 글씨 모드(`html.large-text`)에서 가로 넘침·글자 잘림이 **0** 이어야 한다. 터치 영역 42~44px 이상, 탭·필터는 활성/비활성이 한눈에 구분되는 고대비.
- **iOS Safari 날짜 파싱 호환**: `Date.parse` 에 기대지 말고 안전한 정규식 파서를 쓴다 (`transferPaidParseMs` 12566, `parseDayKey` 5237). `.hwpx`·`.hwp` 생성도 전부 클라이언트 JS(서버·API 0).
- **금액·정산 합계를 건드리면 반드시 검증**: 중복 합산(외상 수금 전환, 같은 주소 묶음, 전주 이월 미수), 팀 섞임(`withTeamRead` 밖에서 쓰기), 옛 데이터 호환(키·값 유지), 0원·빈칸·PP(무상)·수거취소 제외 규칙.
- **뒤로가기(v44)**: 오버레이·팝업은 `history.pushState`/`popstate` 한 겹으로 닫힌다. 새 모달·시트를 만들면 같은 패턴을 따른다 (예: `payerPop` v53).
- **localStorage 쓰기만으로 클라우드 동기화(800ms 디바운스 upsert)와 백업 범위가 결정된다.** 새 키를 추가하면 `isSyncDataKey`(21845) · `wDataKeys`(20641) · 3-way 병합 · 팀 라우팅 · 백업 스코프에 들어갈지 반드시 판단한다.
- `index.html` 상단의 vXX 주석과 `README.md` 최신 절이 이 앱의 **계약서**다. 작업 전에 가장 최근 버전 블록과 관련 절을 먼저 읽는다.
- 화면 문구·토스트·`aria-label` 은 한국어 현장 말투(`수거취소`, `미수거`, `금아침`, `두 팀 값 불러오기`)를 유지한다.

---

## 7. 회귀 테스트 (QuickJS) — 커밋 전 필수

```bash
python3 tests/test_donggu_waste_app_quickjs.py
```

- 저장소 루트 어디서 실행해도 된다(스크립트가 `__file__` 기준으로 저장소 루트를 찾는다). 현재 기준 결과: **`ALL CHECKS PASSED` · 5,309 ok / FAIL 0**.
- 필요한 파이썬 패키지: `pip install quickjs esprima` (필수) · `pillow`(v27 아이콘 검증, 없으면 skip) · `rhwp` CLI(배출신고서 `.hwp` 열림·PDF 검증, 없으면 skip).
- 하는 일: esprima 문법 검사 → 빈 상태 부팅 → 합성 백업 병합 → 수거·접수·정산·신고서·동기화·백업·관리자 등 버전별 회귀 체크 → **저장소 개인정보 0건 스캔**.
- 픽스처는 `tests/fixtures/` 의 합성본만 쓴다(비공개 백업 파일 의존 없음 → 새 클론에서 그대로 실행 가능). 테스트가 만드는 `.hwp/.hwpx/.pdf` 산출물은 임시 폴더(`os.tmpdir()/donggu-waste-app-test-artifacts`, `WASTE_TEST_ARTIFACTS` 로 변경 가능)에만 쓴다.
- 개인정보 스캔은 `tests/` 아래를 제외한 저장소 파일을 검사한다. **새 파일에 고객 이름·전화번호·개인 항목 id·키를 넣지 말 것** — 넣으면 이 스캔이 FAIL 로 잡는다.
- 실패 출력은 `FAIL - 체크 설명 :: 실제값` 형태로 나온다. 고치기 전에 원래 의도(직전 버전의 주석 블록·README 해당 절)를 먼저 확인한다.

---

## 8. 빠른 검색 예시

```bash
# 버전 문자열이 남은 곳 전부
grep -n "v94" index.html sw.js version.json | head
grep -n "v94" tests/test_donggu_waste_app_quickjs.py | head   # 테스트에도 버전 문자열이 박혀 있다
# 특정 저장 키 사용처
grep -n "w.creditPaid\|w.combFriDay\|w.friClose" index.html | head
# 함수 정의 위치 찾기
grep -n "^function " index.html | grep -i comb
# 최신 버전 변경 주석 블록만 보기
grep -n "<!-- v9[0-4]:" index.html | cut -c1-160
```
