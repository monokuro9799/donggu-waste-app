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
| `index.html` | 앱 전체 (UI · 수거 · 접수 · 아파트 · 제니스 · 내장 오프라인 지도 · 선택형 카카오맵 실시간 지도 · 주소 자동완성 · 백업/복원) |
| `manifest.json` | PWA 매니페스트 (`동구 대형폐기물 수거` / `수거관리`, `standalone`) |
| `sw.js` | 서비스 워커 — `index.html` network-first 자동 갱신, 아이콘 등 cache-first, 오프라인 지원 |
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

## 5. 카카오 REST API 키 (선택)

자동완성은 **키 없이도** 앱에 내장된 동구 사전(도로명 300여 개 · 아파트 · 건물 · 공공시설)으로 작동합니다.
`중앙` → 중앙대로, `서린` → 좌천서린엘마르더뷰아파트, `신화` → 신화하니엘 팔라시오, `그라` → 그라시아, `안창` → 안창로 처럼 앞글자만 쳐도 목록이 뜹니다.

카카오 키를 넣으면 같은 목록에 **카카오 지도 검색 결과(정확한 좌표 포함)** 가 함께 추가됩니다.

1. <https://developers.kakao.com> 접속 → 로그인 → **내 애플리케이션** → **애플리케이션 추가하기** (앱 이름 아무거나).
2. 만든 앱 → **앱 키** → **REST API 키** 복사.
3. 앱에서 상단 **설정** → **카카오 REST API 키** 칸에 붙여넣고 **키 저장**.
   (이 기기의 브라우저 `localStorage` 의 `w.cfg.kakaoRestKey` 에만 저장됩니다. 키를 비우면 내장 사전만 사용합니다.)
4. 카카오 로컬 API 는 무료 쿼터가 있으며, 실패하거나 오프라인이면 조용히 내장 사전만 표시됩니다.

> Kakao Developers → 내 애플리케이션 → **플랫폼** 에서 Web 사이트 도메인에 사용하는 주소
> (`https://<계정>.github.io`)를 등록하면 카카오 쪽 제한을 피할 수 있습니다.

---

## 5-1. 카카오맵 실시간 지도 (선택)

기본은 앱에 내장된 **오프라인 지도(BASEMAP)** 로 그려서 신호가 없어도 수거지 핀·동선이 보입니다.
여기에 **카카오 JavaScript 키**를 넣으면 같은 지도 자리에 **카카오맵 실시간 지도**(실제 도로·건물·타일)가 뜨고,
핀·번호·완료/물건없음/`pp` 색·아파트 다이아몬드·동선 선·`내 위치` 버튼이 그대로 연동됩니다.

1. <https://developers.kakao.com> → 내 애플리케이션 → **앱 키** → **JavaScript 키** 복사.
2. 같은 앱 → **플랫폼** → **Web** → 사이트 도메인에 `https://monokuro9799.github.io` 등록.
3. 앱 상단 **설정** → **카카오맵 JavaScript 키 (실시간 지도)** 칸에 붙여넣고 **JavaScript 키 저장**.
   (`localStorage` 의 `w.cfg.kakaoJsKey` 에만 저장되며, 코드·저장소에는 키가 들어가지 않습니다. `w.cfg.*` 라서 덮어쓰기 가져오기에서도 보존됩니다.)
4. 지도 위 **[실시간 | 오프라인]** 칩으로 현장에서 언제든 오프라인 지도로 바꿀 수 있고, 다시 **실시간** 을 누르면 바로 돌아옵니다.
5. 키가 없거나 · 도메인 미등록 · SDK 로드 실패 · 오프라인이면 **조용히 내장 오프라인 지도로 자동 폴백**합니다.
   카카오 SDK·타일(`dapi.kakao.com` 등 외부 요청)은 서비스 워커가 캐시하지 않습니다.

---

## 6. 데이터 백업 · 복원 (JSON 가져오기/내보내기)

상단 **백업** (또는 **설정**) → **데이터 백업 · 복원**:

- **JSON 파일로 내보내기**: 지금 이 기기의 `w.*` 데이터 전체를 `waste-backup-YYYY-MM-DD.json` 파일로 저장합니다.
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

---

## 7. 이 버전에서 달라진 점

1. **정적 링크 제한 제거** — 미니앱 전용 링크 뱅크(`#linkBank` · 100개 링크 제한 · 핀 요청 버튼)를 없애고
   모든 **네이버지도 / 전화** 버튼을 일반 동적 `<a href>` 로 렌더합니다. 기존 항목이든 방금 추가한 항목이든 즉시 작동합니다.
2. **주소 자동완성 + 자유 입력** — 주소 입력란에서 앞글자만 쳐도 내장 동구 사전 목록이 뜨고,
   고르면 **주소 + 좌표(lat/lng)** 가 함께 들어가 지도 핀에 바로 반영됩니다.
   자동완성에서 고르지 않고 `세종가구` · `안창로` · `보리카페` 처럼 직접 적어도 그대로 저장됩니다.
3. **원탭 JSON 가져오기/내보내기** — 위 6번.
4. **단독 앱(PWA)** — 매니페스트·서비스 워커·아이콘 내장, 내장 동구 지도(BASEMAP) 유지,
   `pickle://`·미니앱 안내 문구 제거, 상세 지도는 일반 구글지도 임베드로 교체.
5. **개인정보 0건** — 초기 데이터는 빈 상태이며, 고객 이름·전화번호·손글씨 이미지는 저장소에 포함되지 않습니다.
