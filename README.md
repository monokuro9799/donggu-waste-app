# 동구 대형폐기물 수거 (단독 앱 · PWA + Android APK)

부산 동구 대형폐기물 수거 노트 · 접수 공책을 **단독 앱(PWA)** 으로 독립시킨 저장소입니다.
GitHub Pages 로 웹앱(PWA)을 배포하고, GitHub Actions 로 Android APK 를 자동 빌드합니다.

> **개인정보 안내**
> 이 저장소의 파일에는 **실제 고객 이름 · 전화번호 · 개별 접수 내역 · 손글씨 크롭 사진이 전혀 없습니다.**
> 앱은 빈 상태(오늘 날짜)로 시작하며, 본인 데이터는 각자 폰에서 **설정 → 데이터 백업·복원 → 가져오기** 로만 복원합니다.
> 자동완성에 들어 있는 것은 공개 지리정보(부산 동구 도로명·아파트·건물·공공시설)뿐입니다.

---

## 1. 파일 구성

| 파일 | 설명 |
|---|---|
| `index.html` | 앱 전체 (UI · 수거 · 접수 · 금~목 주간 정산 · 아파트 · 제니스 · 내장 오프라인 지도 · 선택형 카카오맵 실시간 지도 · 주소 자동완성 · 백업/복원) |
| `manifest.json` | PWA 매니페스트 (`동구 대형폐기물 수거` / `수거관리`, `standalone`) |
| `sw.js` | 서비스 워커(v13) — `index.html` network-first 자동 갱신, 아이콘 등 cache-first, 오프라인 지원, `*.supabase.co` 요청은 캐시하지 않고 통과 |
| `supabase/schema.sql` | (선택) Supabase 클라우드 동기화용 `public.waste_state` 테이블 + Row Level Security(RLS) 정책 |
| `supabase/admin_setup.sql` | (선택) 관리자(2차 비밀번호) 1회성 SQL — `admin_config`·`admin_accounts`·`app_devices` + `SECURITY DEFINER` RPC(비번은 pgcrypto 해시, 플레이스홀더를 직접 바꿔 SQL Editor에서 1회 실행). 가입자 목록·팀 변경·차단, 접속 기기 목록·강제 로그아웃(`register_device`·`admin_list_devices`·`admin_revoke_device`) 포함 |
| `supabase/team_share_setup.sql` | (선택 · v13) **팀별 공용 DB(`public.team_state`) + 실제 RLS 승인제** 1회성 SQL — `--` 주석 0개(모바일 붙여넣기 안전). 기존 `waste_state` 최신 행에서 `w.*` → `beomil`, `t2.*` → `choryang` 무손실 시드, 기존 `auth.users` 자동 승인(`active = true`), `is_approved_user()`·`my_team()`·`check_my_approval()`·`admin_upsert_team_state()` 함수와 RLS(승인된 사용자 양 팀 SELECT, INSERT/UPDATE 는 자기 팀만) 포함 |
| `icons/` | `icon-192.png` · `icon-512.png` · `icon-512-maskable.png` · `apple-touch-icon.png` |
| `capacitor.config.json` | Capacitor 설정 (`appId: com.donggu.wastepickup`, `webDir: www`) |
| `package.json` | Capacitor 의존성 (`@capacitor/core` · `cli` · `android`) |
| `.github/workflows/pages.yml` | `main` push 시 GitHub Pages 자동 배포 |
| `.github/workflows/build-apk.yml` | `main` push / 수동 실행 시 debug APK 빌드 → 아티팩트 `donggu-waste-pickup.apk` (90일 보관) |
| `.github/scripts/patch_android_manifest.py` | 빌드 중 `AndroidManifest.xml` 에 `INTERNET` 권한 + `tel:`/`https:` queries 추가 |

---

## 2. GitHub 에 올리기

1. GitHub 에서 새 저장소를 만듭니다. **무료 GitHub Pages 를 쓰려면 Public 저장소**여야 합니다.
   (저장소에는 고객 데이터가 없으므로 public 이어도 개인정보 문제는 없습니다.)
2. 이 폴더(`donggu-waste-app`)의 내용을 저장소 루트에 push 합니다.

```bash
git init
git add .
git commit -m "동구 대형폐기물 수거 단독 앱 (PWA + APK 빌드)"
git branch -M main
git remote add origin https://github.com/<본인계정>/<저장소>.git
git push -u origin main
```

3. 저장소 **Settings → Pages → Build and deployment → Source** 를 **GitHub Actions** 로 한 번 설정하면
   `pages.yml` 이 배포를 마치고 `https://<계정>.github.io/<저장소>/` 주소가 나옵니다.

---

## 3. PWA 로 설치 (Android · iPhone)

GitHub Pages 주소를 Chrome(Android) 또는 Safari(iPhone)로 열고:

- **Android Chrome**: 주소창 오른쪽 ⋮ → **앱 설치** (또는 **홈 화면에 추가**)
- **iPhone Safari**: 공유(□↑) → **홈 화면에 추가**

홈 화면 아이콘(노랑 핀 + 트럭)을 누르면 주소창 없는 단독 앱 화면으로 열립니다.
한 번 열어 두면 지도(BASEMAP)·주소 사전이 내장돼 있어 **오프라인에서도 동구 지도와 수거 목록**이 뜹니다.

---

## 4. Android APK 받기

1. 저장소 상단 **Actions** 탭 → **Build Android APK (debug)** 선택 → **Run workflow** (또는 `main` 에 앱 파일을 push 하면 자동 실행).
2. 빌드가 끝나면 실행 결과 화면 맨 아래 **Artifacts** 에서 `donggu-waste-pickup.apk` 를 내려받습니다.
   (아티팩트는 zip 으로 받아지며, 90일 뒤 자동 삭제됩니다. 다시 받으면 됩니다.)
3. zip 을 풀면 `donggu-waste-pickup.apk` 이 나오고, 폰에서 열어 설치합니다.
   - **출처를 알 수 없는 앱 설치 허용**을 한 번 켜야 할 수 있습니다.
   - 빌드할 때마다 debug 서명 키가 새로 만들어질 수 있어, 기존 설치 위에 덮어쓰기 설치가 거부되면
     먼저 기존 앱을 지우고 다시 설치하면 됩니다. (데이터는 미리 **내보내기** 해 두고, 새로 설치한 뒤 **가져오기** 로 복원)
   - 앱 안에서 전화(`tel:`)·네이버지도·구글지도(`https:`) 링크가 열리도록 `AndroidManifest.xml` 에 권한과 queries 가 추가돼 있습니다.

---

## 5. 주소·장소 검색 (기본 내장 JavaScript 키) · 카카오 REST API 키 (선택)

**JavaScript 키 하나로 실시간 지도 + 주소·장소 검색이 기본 작동해요 (REST API 키는 선택 사항)** — 앱에 내장된 도메인 잠금 JavaScript 키(`DEFAULT_KAKAO_JS_KEY`)의 Kakao Maps JS SDK `libraries=services` 로
`kakao.maps.services.Geocoder.addressSearch`(주소 지오코딩) + `kakao.maps.services.Places.keywordSearch`(장소 검색)를 호출해,
**REST API 키를 넣지 않은 새 기기에서도** 주소·장소 자동완성과 정확한 핀 좌표가 바로 작동합니다.
(`중앙` → 중앙대로, `서린` → 좌천서린엘마르더뷰아파트, `신화` → 신화하니엘 팔라시오, `그라` → 그라시아, `안창` → 안창로` + 카카오 검색 결과)

- 검색 결과가 없거나 SDK 로드 실패·오프라인이면 앱에 내장된 동구 사전(도로명·아파트·건물·공공시설 449곳)으로 조용히 폴백합니다.
- **카카오 REST API 키 (선택)**: 본인 REST API 키를 넣으면 내장 사전·services 검색에 더해 REST 검색을 우선 사용합니다.
  1. <https://developers.kakao.com> 접속 → 로그인 → **내 애플리케이션** → **애플리케이션 추가하기** (앱 이름 아무거나).
  2. 만든 앱 → **앱 키** → **REST API 키** 복사.
  3. 앱에서 상단 **설정** → **카카오 REST API 키** 칸에 붙여넣고 **REST 키 저장**.
     (이 기기의 브라우저 `localStorage` 의 `w.cfg.kakaoRestKey` 에만 저장됩니다. 키를 비우면 기본 내장 JavaScript 키 검색으로 돌아갑니다.)
  4. 카카오 로컬 API 는 무료 쿼터가 있으며, 실패하거나 오프라인이면 조용히 내장 사전만 표시됩니다.

> Kakao Developers → 내 애플리케이션 → **플랫폼** 에서 Web 사이트 도메인에 사용하는 주소
> (`https://<계정>.github.io`)를 등록하면 카카오 쪽 제한을 피할 수 있습니다.

---

## 5-1. 카카오맵 실시간 지도 (기본 내장 키)

앱에는 **도메인 잠금이 완료된 카카오 JavaScript 키**(`DEFAULT_KAKAO_JS_KEY` — `https://monokuro9799.github.io` · `https://localhost` 전용)가 기본 내장되어 있어, **새 기기에서도 링크만 열면 바로 카카오맵 실시간 지도**(실제 도로·건물·타일)가 뜨고
핀·번호·완료/물건없음/`pp` 색·아파트 다이아몬드·`내 위치` 버튼이 그대로 연동됩니다.
같은 JavaScript 키에 `&libraries=services` 로 불러오는 검색 서비스(Places·Geocoder)로 주소·장소 자동완성과 핀 좌표 변환도 기본 작동합니다(5번).
JavaScript 키는 등록된 도메인에서만 작동하도록 카카오가 잠가 주므로 코드에 내장해도 안전합니다.
반면 **REST API 키는 도메인 잠금이 없어 절대 내장하지 않습니다**(아래 5번의 `w.cfg.kakaoRestKey` — 사용자가 설정 시트에서만 직접 입력).

- **기본 정렬은 `노트순`(입력순)** 이고, 기본 화면은 **핀과 번호만** 표시합니다.
- 지도 상단의 작은 **`경로선` 토글(기본 OFF)** 을 켜면 현재 순서대로 연결선(오프라인 지도 SVG 점선 · 카카오맵 Polyline)이 그려지고, 다시 누르면 사라집니다. `동선순` 정렬은 정렬 칩에서 고를 수 있습니다.

- **다른 키로 바꾸기 (선택)**: 앱 상단 **설정** → **카카오맵 JavaScript 키 (실시간 지도)** 칸에 붙여넣고 **JavaScript 키 저장**. `localStorage` 의 `w.cfg.kakaoJsKey` 에 저장된 값이 있으면 기본 내장 키보다 우선 사용하며, **JavaScript 키 삭제**를 누르면 기본 내장 키로 돌아갑니다. (`w.cfg.*` 라서 덮어쓰기 가져오기에서도 보존됩니다.)
  - 발급: <https://developers.kakao.com> → 내 애플리케이션 → **앱 키** → **JavaScript 키** 복사 → **플랫폼** → **Web** → 사이트 도메인에 사용하는 주소 등록.
- 지도 위 **[실시간 | 오프라인]** 칩으로 현장에서 언제든 오프라인 지도(BASEMAP, 신호 없어도 핀·번호 표시)로 바꿀 수 있고, 다시 **실시간** 을 누르면 바로 돌아옵니다.
- 도메인 미등록 · SDK 로드 실패 · 오프라인이면 **조용히 내장 오프라인 지도로 자동 폴백**합니다.
  카카오 SDK·타일(`dapi.kakao.com` 등 외부 요청)은 서비스 워커가 캐시하지 않습니다.

---

## 5-2. 클라우드 동기화 (선택 · Supabase 무료 · 서울 리전 `ap-northeast-2`)

로그인하지 않아도 앱은 **이 기기 안 로컬 저장만으로 100% 그대로** 작동합니다.
같은 이름·비밀번호로 다른 기기(또는 동료 폰)에서 데이터를 이어 쓰고 싶을 때만 켜는 **선택 기능**입니다.

> **기본 내장 공개 설정** — 앱에는 공개 브라우저 설정(**Project URL + Publishable key**, RLS 로 보호되는 공개용 키)이 `DEFAULT_SUPABASE_URL` · `DEFAULT_SUPABASE_KEY` 로 들어 있습니다.
> 그래서 **새 기기에서 링크만 열어도**(빈 `localStorage`) 바로 시작 로그인 게이트(`#authGate`)가 떠서 이름·비밀번호로 로그인/회원가입할 수 있습니다.
> 설정 시트에서 직접 저장한 `w.cfg.supabaseUrl` · `w.cfg.supabaseAnonKey` 값이 있으면 그 값을 우선 사용하고, **삭제**하면 기본 내장 설정으로 돌아갑니다.
> 비밀 키(secret key · `service_role`)는 앱·저장소 어디에도 넣지 않습니다.

**한글 이름 로그인** — 화면에서 이메일 없이 `이름(한글 가능)` + `비밀번호`만 입력합니다.
앱이 이름을 기기 안에서 UTF-8 hex(소문자)로 바꿔 `<hex>@donggu-waste.local` 가상 이메일로 Supabase Auth에 전달하므로,
같은 이름은 항상 같은 계정이 되고 화면에는 한글 이름만 표시됩니다.

### 3분 설정법

1. <https://supabase.com> 접속 → 로그인 → **New project**.
   - 이름·Database Password 는 아무거나(따로 적어 둠), **Region 은 `Northeast Asia (Seoul)` = `ap-northeast-2`** 선택.
2. 프로젝트가 열리면 왼쪽 **SQL Editor** → **New query** → 이 저장소의 [`supabase/schema.sql`](supabase/schema.sql) 내용을 그대로 붙여넣고 **Run**.
   - `public.waste_state` 테이블과 **RLS(본인 행 `auth.uid() = user_id` 만 SELECT/INSERT/UPDATE/DELETE)** 정책이 만들어집니다.
   - 이어서 [`supabase/admin_setup.sql`](supabase/admin_setup.sql)(또는 주석 없는 [`supabase/admin_setup_min.sql`](supabase/admin_setup_min.sql))을 실행해 관리자 2차 비번·가입자 관리를 준비합니다.
   - **v13 팀 공용 DB·승인제**를 쓰려면 [`supabase/team_share_setup.sql`](supabase/team_share_setup.sql)을 한 번 더 실행합니다(관리자 SQL 다음). 기존 `waste_state` 최신 데이터가 `team_state`의 `beomil`·`choryang` 행으로 자동 이관되고, 기존 계정은 `active = true`로 자동 승인되며, 앞으로 새로 가입한 계정은 관리자가 `승인 / 해제`를 누르기 전까지 `team_state`를 읽거나 쓸 수 없습니다.
3. 왼쪽 **Authentication** → **Sign In / Providers** (또는 **Providers**) → **Email** → **Confirm email 을 반드시 끄기(OFF)** → Save.
   - 앱이 받을 수 없는 `@donggu-waste.local` 가상 이메일을 쓰기 때문에 이 설정이 **필수**입니다. 켜져 있으면 회원가입 후 바로 로그인되지 않습니다.
4. 왼쪽 **Project Settings → API** (또는 **Data API**) 에서 **Project URL** 과 **`anon` public** 키(또는 Publishable key)를 복사합니다.
   - `service_role` · secret 비밀 키는 절대 넣지 마세요.
5. 앱 상단 **동기화** 버튼(또는 **설정 → 클라우드 동기화**) → **Supabase Project URL** 과 **Supabase Publishable Key** 칸에 붙여넣고 **Supabase 설정 저장**.
   - 두 값은 이 기기의 `localStorage` `w.cfg.supabaseUrl` · `w.cfg.supabaseAnonKey` 에만 저장되며, **클라우드·백업에는 들어가지 않습니다.** 직접 저장한 값이 없으면 내장된 기본 공개 설정을 사용합니다.
   - **삭제** 버튼을 누르면 저장한 값이 지워지고 기본 내장 공개 설정으로 돌아갑니다(로그인 세션도 정리).
   - **Project URL 은 오리진만 자동으로 남깁니다.** Data API 화면의 Copy 버튼이 주는 `https://<ref>.supabase.co/rest/v1` 처럼 경로·공백·끝 슬래시가 붙어 있어도 저장할 때와 요청할 때 모두 `https://<ref>.supabase.co` 로 정리하므로 그대로 붙여넣어도 됩니다(`Invalid path specified in request URL` 방지).
6. 설정을 저장하면 앱 첫 화면에 **시작 로그인 게이트(`#authGate`)** 가 뜹니다. **이름(한글 가능)** 과 **비밀번호(6자 이상)** 를 넣고 **범일팀 / 초량팀** 칩을 고른 뒤 **회원가입** → 바로 로그인·동기화됩니다.
   - 고른 팀은 계정 정보(`user_metadata.team`)에 저장되고, 다른 기기에서 로그인하면 그 팀으로 자동 전환됩니다.
   - **자동 로그인** 체크(기본 켜짐): 앱을 껐다 열어도 로그인 화면 없이 바로 내 팀으로 진입·자동 동기화(`localStorage` `w.sync.session`). 체크를 끄면 `sessionStorage` 에만 세션을 저장해 브라우저/앱을 닫으면 다시 로그인 화면이 뜹니다.
   - **오프라인으로 계속**: 이번 탭에서는 로그인 없이 로컬 데이터만 사용(`sessionStorage` skip 플래그). **동기화 서버 설정**: 설정 시트의 클라우드 동기화 칸 열기.

### 동기화 동작

- **로그인할 때**: 이 기기의 데이터(`w.*` + `t2.*`, 단 `w.cfg.*` · `w.sync.*` 제외)를 클라우드와 **양방향 병합**합니다. 서버 값이 더 최신이면 그 값을 받고, 로컬에만 있는 키는 업로드합니다.
- **v13 팀 공용 동기화 (`public.team_state`)**: `beomil` 행에는 `w.*` 키만, `choryang` 행에는 `t2.*` 키만 저장·병합합니다(`w.cfg.*` · `w.sync.*` 는 절대 업로드 금지). 승인된 계정은 **양 팀 모두 열람**할 수 있지만 **수정·업로드는 자기 소속 팀(`my_team()`) 행만** 가능합니다(DB RLS). `team_share_setup.sql` 미실행(404)이면 기존 개인 `waste_state` 로 자동 폴백합니다.
- **승인 대기 · 차단**: 새로 가입한 계정은 관리자가 `🔒 관리자 → 가입자`에서 **`승인 / 해제`**를 누르기 전까지 동기화가 잠깁니다. 이때 상단 배지는 **`승인 대기`** 이고 안내 문구 `관리자 승인 대기 중이에요 · 승인 후 팀 데이터가 동기화돼요.` 가 표시되며, **이 기기의 로컬 데이터는 건드리지 않아** 오프라인처럼 그대로 사용할 수 있습니다.
- **보기 전용 · 마스터 편집**: 다른 팀 데이터를 보고 있을 때는 헤더 아래 **`보기 전용 (다른 팀)`** 배지가 뜨고 수정·추가·삭제·완료 토글이 막힙니다(로컬 저장도 차단 + 안내 토스트, 클라우드 `team_state` 덮어쓰기 없음). `🔒 관리자` 모달에서 2차 비번을 잠금 해제한 동안 **`마스터 편집 ON`** 을 켜면 배지가 **`🔓 마스터 편집 중`** 으로 바뀌고, 다른 팀 수정·저장은 `admin_upsert_team_state` RPC 로 클라우드에 반영됩니다. `다시 잠금` · 로그아웃 · 창 닫기(페이지 새로고침) 시 자동으로 OFF 복귀하며, 관리자 비번·마스터 편집 상태는 `localStorage` · `sessionStorage` 에 절대 저장하지 않습니다.
- **그 뒤로**: 데이터를 바꾸면 **800ms 디바운스** 뒤 자동 upsert, 앱을 다시 열거나 화면에 포커스가 돌아오면 최신 상태를 받아옵니다. **지금 동기화** 버튼으로 바로 맞출 수도 있습니다.
- **상태 배지** (상단 제목 옆, 두 값이 저장되면 표시): `오프라인` · `로그인 필요` · `승인 대기` · `동기화 중` · `동기화됨`.
- **로그아웃**: 세션(`w.sync.session`, `localStorage`·`sessionStorage` 둘 다)만 지우고 **이 기기의 데이터는 그대로** 남기며, 즉시 시작 로그인 게이트(`#authGate`)로 돌아갑니다.
- **무료 한도**: 개인 사용에는 충분하지만(DB 500MB 등), 무료 프로젝트는 한동안 접속이 없으면 일시정지될 수 있습니다. 그때는 Supabase 대시보드에서 Restore 를 누르면 됩니다.

---

## 5-3. 팀 전환 (헤더 왼쪽 상단 `범일팀 ▾` → 드롭다운)

헤더 왼쪽 상단의 현재 팀 버튼(**`범일팀 ▾`** / **`초량팀 ▾`**)을 누르면 작은 드롭다운 메뉴가 열리고 **범일팀 / 초량팀**을 골라 바꿉니다(선택하면 메뉴가 닫힘). 가로 세그먼트 바는 없애 화면을 넓게 씁니다. 두 팀 데이터는 완전히 분리됩니다. (로그인 화면 `#authGate` 에는 기존처럼 `범일팀 | 초량팀` 선택 칩이 있습니다.)

- **범일팀(내 팀, 기본값)** — 기존 저장 키 `w.*` 를 **그대로** 사용합니다. 기존 백업 파일(`w.*` 146키 등)과 100% 호환입니다.
- **초량팀** — 같은 구조·같은 기능(수거·접수·아파트 추가·전화 오전/오후 집계·검색·가격/결제 합계·순서 변경·지도)을 저장 키만 `t2.*` 로 바꿔 완전히 분리합니다. 처음엔 빈 상태이고, `+ 직접 추가` · `+ 새 접수` · `+ 아파트 추가` 가 모두 똑같이 작동합니다.
- 현재 선택한 팀은 `w.cfg.activeTeam`(`beomil` / `choryang`)에 저장되며, **공통 설정**(`w.cfg.*` — 카카오 키·Supabase 설정·현재 팀)은 두 팀이 함께 씁니다.
- JSON **내보내기** 와 클라우드 동기화는 `w.*` 와 `t2.*` 를 **모두** 포함합니다(단 `w.cfg.*` · `w.sync.*` 는 제외). 다만 v13 팀 공용 동기화의 **수정·업로드는 내 소속 팀만** 가능하고, 다른 팀은 보기 전용(`보기 전용 (다른 팀)` 배지)입니다.
- 내보낸 백업을 **가져오기** 하면 `w.*` 키는 항상 **범일팀** 자리로, `t2.*` 키는 **초량팀** 자리로 복원됩니다.
- 로그인/회원가입 설정 시트와 시작 로그인 게이트(`#authGate`)에도 **범일팀 | 초량팀** 선택 칩이 있어, 가입·로그인과 함께 팀을 고를 수 있습니다.

---

## 5-4. 주간 정산 탭 (`수거 | 접수 | 정산` · 금요일 ~ 목요일)

모드 바 오른쪽의 작은 **`정산`** 탭을 누르면 현재 선택한 팀(범일팀/초량팀) 데이터만 자동으로 모아 **금요일 ~ 목요일** 주간 정산을 보여줍니다.

- **정산 주간**: 기준 날짜가 속한 **금요일 00:00 ~ 다음 목요일 23:59 (KST 날짜 기준)**. 금요일이면 그날부터 다음 목요일까지(`오늘~오늘+6`), 토~목요일이면 직전 금요일부터 그 주 목요일까지. 예: `2026-12-22 (화)` → `2026-12-18 (금) ~ 2026-12-24 (목)`.
- **주간 이동**: 상단 `‹ 이전 주` / 기간 표시(`2026-12-18 (금) ~ 2026-12-24 (목)`) / `다음 주 ›` 버튼과 `이번 주` 버튼.
- **주간 총합계 카드**: 큰 총 합계(원)와 총 건수, 결제 수단별 칩(`현금`·`카드` 초록 `#E8F8EE`/`#15803D`, `송금` 파랑 `#EBF3FF`/`#1D4ED8`), 가격만 있고 결제 수단이 미확정인 건이 있을 때만 `미분류` 칩. `현금 + 카드 + 송금 + 미분류 === 총 합계`가 항상 맞습니다. 아래 참고 줄 `가격 미입력 N건 · 미수거 M건`.
- **금~목 일별 합계 7줄**: `MM/DD (요)` · 건수 · `현금` · `카드` · `송금` · 일 합계. 건수 0인 날은 흐리게 `—`, 오늘 날짜 행에는 `오늘` 배지. 각 날짜 행을 누르면 그 날짜의 **`접수` 탭**으로 바로 이동해 빠진 가격을 입력·수정할 수 있습니다.
- **집계 대상**: 일반 항목(base + addedItem, 숨김 제외) + 제니스 + 추가 아파트 세대 전부. `payMethod` 기준으로 현금/카드/송금 분류하고, 없으면 `payType === 'transfer'`는 송금, 그 밖의 가격 있는 건은 미분류로 셉니다.

---

## 5-5. 팀 공용 DB · 승인제 · 보기 전용/마스터 편집 (v13)

`supabase/team_share_setup.sql` 을 실행하면 앱이 자동으로 **팀 공용 `public.team_state`** 를 사용합니다(기존 `waste_state` 는 백업용으로 그대로 보존).

- **테이블**: `team` (`beomil` · `choryang` 중 하나, PK) · `state jsonb` · `updated_at` · `updated_by`. `beomil` 행에는 `w.*` 키만, `choryang` 행에는 `t2.*` 키만 저장합니다.
- **무손실 이관**: `waste_state` 에서 가장 최근 `updated_at` 행의 `w.*` → `beomil`, `t2.*` → `choryang` 으로 `on conflict (team) do nothing` 시드합니다.
- **승인제(RLS)**: 기존 `auth.users` 계정은 실행 시 `admin_accounts.active = true` 로 자동 승인됩니다. 새 가입 계정은 `admin_accounts` 행이 없어 `is_approved_user() = false` → 관리자가 `🔒 관리자 → 가입자` 에서 **`승인 / 해제`**(`미승인/차단` 배지)를 누르기 전까지 `team_state` SELECT/INSERT/UPDATE 전부 차단됩니다.
- **열람·수정 권한**: 승인된 사용자는 **양 팀 SELECT** 가능(`is_approved_user()`), **INSERT/UPDATE 는 자기 팀만**(`team = my_team()`). `my_team()` 은 `admin_accounts.team` → `auth.users.raw_user_meta_data.team` → 기본 `beomil` 순서. 관리자 탭에서 `팀 변경` 하면 다음 동기화/로그인 때 새 팀이 수정 가능 팀으로 즉시 전환됩니다.
- **보기 전용 (다른 팀)**: 내 소속 팀이 아닌 팀을 볼 때 헤더 아래 배지가 뜨고, 로컬 수정도 막으며(안내 토스트) 클라우드 `team_state` 를 덮어쓰지 않습니다.
- **마스터 편집 ON / OFF**: `🔒 관리자` 모달 안의 토글 버튼(2차 비번이 메모리에 잠금 해제된 동안에만 활성화). ON 이면 다른 팀을 보고 있어도 `🔓 마스터 편집 중` 배지가 표시되고, 다른 팀 수정·저장은 `admin_upsert_team_state(p_pw, p_team, p_state)` RPC 로 저장됩니다. `다시 잠금` · 로그아웃 · 페이지 새로고침 시 메모리의 `ADMIN.pw` 와 함께 자동 OFF 복귀합니다.
- **폴백**: SQL 미실행으로 `team_state` 가 404 이면 앱은 기존 개인 `public.waste_state` 동기화로 자동 폴백해 이전 버전과 호환됩니다.

---

## 6. 데이터 백업 · 복원 (JSON 가져오기/내보내기)

상단 **백업** (또는 **설정**) → **데이터 백업 · 복원**:

- **JSON 파일로 내보내기**: 지금 이 기기의 **범일팀(`w.*`) + 초량팀(`t2.*`)** 데이터 전체를 `waste-backup-YYYY-MM-DD.json` 파일로 저장합니다. (공통 설정 `w.cfg.*` · 세션 `w.sync.*` 는 내보내지 않습니다.)
  (브라우저/웹뷰가 파일 저장을 막으면 자동으로 텍스트 복사로 대체합니다.)
- **텍스트로 복사**: 같은 JSON 을 클립보드에 복사합니다.
- **가져오기**:
  - **JSON 파일 선택** — 백업 파일을 고르면 아래 칸에 내용이 채워집니다.
  - **JSON 붙여넣기** — 파일 내용을 그대로 붙여넣어도 됩니다. (`{"values":{...}}`, `{"data":{"values":{...}}}`, `{"w.키":"값"}` 형태 모두 인식)
  - **내용 확인** — 적용 전에 *키 개수 · 수거지 · 아파트 단지/세대 · 날짜 · 완료/가격 건수* 를 미리 보여 줍니다.
  - **병합** — 기존 데이터는 두고 백업의 키만 덮어씁니다. (기본값)
  - **덮어쓰기** — 기존 수거 데이터(`w.*`)를 지우고 백업으로 교체합니다. (`w.cfg.*` 설정 키는 보존)
  - **가져오기 적용** — 한 번에 적용하고 화면을 새로 그립니다.

`w.addedItem.*` · `w.addedIds.*` · `w.aptMeta.*` · `w.aptUnit.*` · `w.aptIds.*` · `w.order.*` · `w.done.*` · `w.price.*` 등 기존 미니앱 키와 100% 호환됩니다.
초량팀 데이터는 같은 구조에 접두사만 `t2.*` 를 씁니다(예: `t2.addedItem.*` · `t2.addedIds.*` · `t2.aptMeta.*`).

---

## 7. 이 버전에서 달라진 점

1. **한글 이름 로그인 + 선택형 클라우드 동기화 (Supabase)** — 5-2번. 이메일 없이 `이름 + 비밀번호` 로 로그인/회원가입, 로그인 시 양방향 병합, 변경 시 800ms 디바운스 자동 저장, 상단 `동기화` 버튼·상태 배지(`오프라인`/`로그인 필요`/`동기화 중`/`동기화됨`). 로그인하지 않아도 로컬 전용으로 100% 동작합니다.
2. **헤더 왼쪽 상단 팀 버튼 `범일팀 ▾` → 드롭다운으로 `범일팀` / `초량팀` 전환** — 5-3번. 가로 팀 세그먼트 바를 없애고 현재 팀 버튼 + 드롭다운으로 바꿨습니다. 범일팀은 기존 `w.*`, 초량팀은 `t2.*` 로 데이터를 완전 분리(공통 설정 `w.cfg.*` 는 공유).
3. **v13 팀 공용 DB · 실DB 승인제 · 보기 전용/마스터 편집** — [`supabase/team_share_setup.sql`](supabase/team_share_setup.sql)(`--` 주석 0개) + 서비스 워커 `CACHE_NAME` `donggu-waste-pickup-v12` → `v13`.
   - **팀별 공용 `public.team_state`** — `beomil` 행(`w.*` 만) · `choryang` 행(`t2.*` 만)을 승인된 팀원끼리 실시간 병합·공유. 기존 `waste_state` 최신 행을 무손실 시드하고 `waste_state` 는 백업용으로 유지. `team_state` 404 시 `waste_state` 로 자동 폴백. `sw.js` 캐시 `donggu-waste-pickup-v13`.
   - **실제 DB RLS 승인/차단** — 기존 가입자 자동 `active = true` 승인, 새 가입자는 `미승인/차단` 상태로 시작해 관리자 `가입자` 탭의 **`승인 / 해제`** 전까지 `team_state` 접근 불가. 미승인/차단 계정은 상단 배지 **`승인 대기`** + `관리자 승인 대기 중이에요 · 승인 후 팀 데이터가 동기화돼요.` 안내(로컬 데이터 무손실·로컬 사용 가능).
   - **양 팀 열람 / 내 팀만 수정** — 승인된 계정은 `team_state` 양 팀 SELECT 가능, INSERT/UPDATE 는 `team = public.my_team()` 인 자기 팀 행만. 다른 팀을 보는 중에는 헤더 아래 **`보기 전용 (다른 팀)`** 배지 + 로컬 수정 차단 + 클라우드 덮어쓰기 방지.
   - **마스터 편집** — `🔒 관리자` 모달의 `마스터 편집 ON / OFF` 토글(2차 비번 메모리 잠금 해제 중에만 활성). ON 이면 **`🔓 마스터 편집 중`** 배지가 뜨고 다른 팀 저장은 `admin_upsert_team_state(p_pw, p_team, p_state)` RPC 로 처리. `다시 잠금` · 로그아웃 · 페이지 새로고침 시 자동 OFF.
   - **이전 v12 관리자** — `서비스 워커 v12` — `CACHE_NAME` `donggu-waste-pickup-v11` → `v12`.
   - **관리자(2차 비밀번호) 시트** — 로그인된 상태에서 `설정` 시트 맨 아래에 작은 `🔒 관리자` 버튼이 나타납니다(오프라인 모드 숨김). 누르면 **로그인 비밀번호와 다른 관리자 전용 2차 비밀번호**를 항상 새로 묻고, Supabase DB 안의 `SECURITY DEFINER` RPC(`admin_list_users` = pgcrypto `crypt` 검증)로 확인되면 **`가입자` | `접속 기기`** 2개 탭이 열립니다. `가입자` 탭에는 이름 · `범일팀`/`초량팀` 배지 · `활성`/`차단` · 가입일과 **팀 변경(`범일팀 ↔ 초량팀`) · 차단/해제** 버튼, `접속 기기` 탭에는 이름 · 기기 라벨(`Android · Chrome`, `iPhone · Safari` 등) · 마지막 접속 · `이 기기` 배지 · `해제됨`/`활성`과 **`강제 로그아웃`** 버튼이 있습니다. 비밀번호는 메모리에만 잠깐 두고 시트를 닫으면 즉시 파기하며 `localStorage`·`sessionStorage`·백업·클라우드 어디에도 저장하지 않습니다. 관리자 비번·해시는 앱/GitHub 코드에 0건입니다. SQL 미실행(404/undefined function)이면 `먼저 Supabase SQL Editor에서 admin_setup.sql을 실행해 주세요.` 안내를 띄웁니다. `admin_verify`·`admin_set_user_active`·`admin_set_user_team`·`admin_change_password` RPC와 시트 안 `관리자 비밀번호 변경`도 함께 들어 있습니다.
   - **접속 기기 · 강제 로그아웃** — 기기마다 랜덤 `w.cfg.deviceId`(이 기기 `localStorage`에만 · `w.cfg.*` 라 클라우드·백업 제외)와 `userAgent` 기반 라벨(`Android · Chrome`, `iPhone · Safari` 등)을 자동 생성하고, 로그인 성공·동기화 때마다 `register_device` RPC 로 `app_devices`에 등록합니다(SQL 미실행 404는 조용히 무시). 관리자가 `강제 로그아웃`한 기기는 다음 동기화 때 `register_device`가 `false`를 반환하면 즉시 로컬 세션(`w.sync.session`)을 지우고 `#authGate` 로그인 화면으로 돌아가며 `"관리자에 의해 로그아웃된 기기예요."` 를 안내합니다.
   - **도메인 잠금 Kakao JavaScript 키 + services 검색 전환** — SDK URL 에 `&libraries=services` 를 붙이고, `w.cfg.kakaoRestKey` 가 비어 있으면(새 폰 포함) `kakao.maps.services.Geocoder.addressSearch` + `kakao.maps.services.Places.keywordSearch` 로 실시간 주소·장소 검색·자동완성·핀 좌표 변환을 자동 수행합니다. `kakaoRestKey` 를 직접 넣어 둔 경우엔 기존 REST 호출을 우선 사용하고, 실패·오프라인이면 내장 동구 사전 449곳으로 폴백합니다. 설정 시트 문구도 "JavaScript 키 하나로 실시간 지도 + 주소·장소 검색이 기본 작동해요 (REST API 키는 선택 사항)" 로 정리했습니다.
   - (v10) `*.supabase.co` 요청은 캐시하지 않고 통과.
   - **카카오맵 JavaScript 키 기본 내장** — 도메인 잠금(`https://monokuro9799.github.io` · `https://localhost`)이 완료된 `DEFAULT_KAKAO_JS_KEY` 를 내장해 새 기기·빈 `localStorage` 에서도 링크만 열면 바로 실시간 카카오맵을 시도합니다. `w.cfg.kakaoJsKey` 에 직접 저장한 값이 있으면 그 값을 우선 사용하고, **JavaScript 키 삭제**는 기본 내장 키로 되돌립니다. REST API 키는 도메인 잠금이 없어 내장하지 않습니다.
   - **Supabase 공개 설정 기본 내장** — `DEFAULT_SUPABASE_URL` · `DEFAULT_SUPABASE_KEY`(Project URL + Publishable key, RLS 보호)를 내장해 새 기기·빈 `localStorage` 에서도 링크만 열면 바로 `#authGate` 로그인 화면이 뜹니다. `w.cfg.supabaseUrl` · `w.cfg.supabaseAnonKey` 가 있으면 그 값을 우선 사용하고, 설정 시트의 **삭제**는 기본 내장 설정으로 안전하게 되돌립니다.
   - **지도 기본은 핀만 · 경로선 토글(기본 OFF)** — 기본 정렬을 `동선순`에서 `노트순`(입력순)으로 바꾸고, 오프라인 지도 SVG(`.ovroute`)와 카카오맵 `Polyline` 모두 기본 상태에서는 그리지 않습니다. 지도 상단(전체화면 포함)의 작은 **`경로선`** 버튼을 켰을 때만 현재 순서대로 연결선을 표시합니다. 핀 클릭 상세 카드 · `내 위치` 파란 점 · 완료/`pp`/아파트 스타일은 그대로입니다.
   - **금~목 주간 정산 탭(`정산`)** — 모드 바에 작은 `정산` 탭 추가(`수거 | 접수 | 정산`). 현재 팀 데이터만 모아 금요일~목요일 주간 총합계(현금·카드·송금·미분류 칩 + 총 건수 + `가격 미입력 N건 · 미수거 M건`)와 금~목 일별 합계 7줄을 표시. 이전 주/다음 주/이번 주 이동, 날짜 행 탭 → 그 날짜 `접수` 탭 이동.
   - **수정 모달 빨간 삭제 버튼** — 접수 수정 · 수거 수정 · 제니스 수정 · 아파트 세대 수정 모달 하단에 `삭제` 버튼(`#FEF2F2` 배경 · `#DC2626` 글씨/테두리). 한 번 확인(`이 항목을 삭제할까요?`) 후 추가 항목(`w.addedItem.<id>`)은 `w.addedIds.*` · `w.done.*` · `w.price.*` · `w.order.*` · `w.hide.*` 등 관련 키까지 정리해 삭제, 노트 원본(기본) 항목은 `w.hide.<id>` 숨김, 아파트 세대·제니스는 해당 세대 키 삭제. 토스트 `삭제했어요` + 자동 동기화.
   - **접수 필터 칩 중복 카운트 해소** — `전체 | 현금 | 카드 | 송금 | 미정 | 미수거` 순서. `현금`·`카드`는 가격의 결제 방법이 확정된 항목만, `송금`은 송금 확정 또는 송금 접수, 나머지(`현금/카드`만 지정된 미확정·결제 방식 미입력)는 `미정`으로 분리해 `현금 + 카드 + 송금 + 미정 === 전체`가 항상 성립.
   - **Supabase URL 오리진 정규화** — `/rest/v1` 등 경로가 붙은 Project URL 을 붙여넣어도 `https://<ref>.supabase.co` 오리진만 저장·사용.
   - **시작 로그인 게이트 선택 팀 칩 대비 수정** — 선택된 칩(`aria-pressed="true"` · `.on`)을 진한 네이비(`#14181F`) 배경 + 흰 글씨(`#FFFFFF`, `font-weight:700`)로 표시.
   - **결제 수단 색상 통일** — `현금`·`카드`는 초록 계열(`#E8F8EE` 배경 · `#15803D` 글씨 · `#86EFAC` 테두리, 선택 시 `#16A34A` + 흰 글씨), `송금`은 파랑 계열(`#EBF3FF` 배경 · `#1D4ED8` 글씨 · `#93C5FD` 테두리, 선택 시 `#2563EB` + 흰 글씨)로 배지·선택 버튼·가격 필·결제 수단별 합계 줄 전체에 적용.
   - **접수 탭 결제·미수거 필터** — `전체 | 현금 | 카드 | 송금 | 미수거` 칩 바(개수 표시)로 일반 접수·제니스·아파트 세대 목록을 필터링. `미수거`는 `!done`만, 결제 수단 필터는 가격의 결제 방법(없으면 접수 방식 `송금`/`현금·카드`) 기준이며 검색어와 AND로 적용.
4. **정적 링크 제한 제거** — 미니앱 전용 링크 뱅크(`#linkBank` · 100개 링크 제한 · 핀 요청 버튼)를 없애고
   모든 **네이버지도 / 전화** 버튼을 일반 동적 `<a href>` 로 렌더합니다. 기존 항목이든 방금 추가한 항목이든 즉시 작동합니다.
5. **주소 자동완성 + 자유 입력** — 주소 입력란에서 앞글자만 쳐도 내장 동구 사전 목록이 뜨고,
   고르면 **주소 + 좌표(lat/lng)** 가 함께 들어가 지도 핀에 바로 반영됩니다.
   자동완성에서 고르지 않고 `세종가구` · `안창로` · `보리카페` 처럼 직접 적어도 그대로 저장됩니다.
6. **원탭 JSON 가져오기/내보내기** — 위 6번.
7. **단독 앱(PWA)** — 매니페스트·서비스 워커·아이콘 내장, 내장 동구 지도(BASEMAP) 유지,
   `pickle://`·미니앱 안내 문구 제거, 상세 지도는 일반 구글지도 임베드로 교체.
8. **개인정보 0건** — 초기 데이터는 빈 상태이며, 고객 이름·전화번호·손글씨 이미지는 저장소에 포함되지 않습니다. 코드에 들어 있는 값은 RLS 로 보호되는 공개 Project URL·Publishable key 와 도메인 잠금이 걸린 카카오 JavaScript 키뿐이며, 비밀 키(secret key · `service_role`)·카카오 REST API 키·비밀 값은 0건입니다.
9. **시작 로그인 게이트 · 자동 로그인** — Supabase 설정(내장 기본값 또는 저장값)이 있고 로그인 세션이 없으면 앱 첫 화면에 `#authGate`(팀 선택 칩 · 이름 · 비밀번호 · `자동 로그인` 체크박스 · `오프라인으로 계속` · `동기화 서버 설정`)를 띄웁니다. `자동 로그인` ON(기본)이면 `localStorage`의 `w.sync.session`에 저장해 다시 열어도 바로 진입+자동 동기화, OFF면 `sessionStorage`에만 저장해 닫으면 로그인 화면이 다시 뜹니다. 로그아웃하면 두 저장소의 세션을 지우고 로그인 화면으로 돌아갑니다. `오프라인으로 계속` 을 고르면 이번 탭에서는 로그인 없이 로컬 데이터만 사용합니다.
