/* 동구 대형폐기물 수거 — 오프라인 캐시 서비스 워커 (v95)
 *  - index.html(탐색 요청): network-first → 새 버전이 올라오면 자동 갱신, 오프라인이면 캐시
 *  - 아이콘·manifest 등 정적 자산: cache-first + 백그라운드 갱신
 *  - 카카오 로컬 API·카카오맵 SDK(dapi.kakao.com)·타일·구글지도 등 외부(다른 origin) 요청은 캐시하지 않고 그대로 통과
 *  - Supabase(클라우드 동기화: *.supabase.co 의 Auth·REST 요청)는 절대 캐시하지 않고 그대로 통과
 *  - version.json(새 버전 확인용)은 캐시하지 않고 네트워크로 그대로 통과
 *  - v26: 동시 수정 안전 병합(건별 3-way merge)·로그인 로딩 오버레이는 index.html 로컬 로직 — 캐시 정책 변경 없이 CACHE 이름만 v26 으로 올림
 *  - v27: Android APK 런처 아이콘을 웹앱 아이콘과 통일(빌드 스크립트 .github/scripts/patch_android_icons.py) — 앱 화면·캐시 정책 변경 없이 CACHE 이름만 v27 로 올림
 *  - v28: 수거 탭 지도 전체화면 카드에서 수거 체크 · 가격 입력(아파트 묶음 핀은 세대별) — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v28 로 올림
 *  - v29: 지도 전체화면 핀 선택 카드(#fsInfo)에 신청인 이름 작게 표시(아파트 세대 목록 줄에도) — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v29 로 올림
 *  - v30: 헤더 게시판 버튼(설정 왼쪽) · 두 팀 공용 공지·게시판·댓글·계정별 읽음 N 배지(Supabase board_posts/board_comments/board_reads) — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v30 로 올림
 *  - v31: 로그인 화면에서 클라우드 동기화(서버 설정 · Supabase URL/Key · 저장/삭제) 숨김 · 강제 로그아웃(revoked)된 기기도 이름+비밀번호로 새로 로그인하면 풀림(register_device p_force_relogin · supabase/register_device_fix.sql) — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v31 로 올림
 *  - v32: 제니스 아파트 101~108동 칩을 누르면 그 동만 보기(다시 누르면 전체) · 결제 필터와 AND 조합 · 날짜/탭 전환 시 해제 · 접수 탭 주간 요일 칸 서브텍스트 제거 · PP(무상) 건은 가격·결제 입력 없이 무상 칩/카운트로 분리하고 합계·미입력 경고·송금 대조에서 제외 — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v32 로 올림
 *  - v33: 정산 탭 '범일+초량 합산 정산' 카드(수동 [두 팀 값 불러오기] · 직접 수정 · combSettle.<주> 로컬 저장) — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v33 으로 올림
 *  - v34: 정산 탭 '범일+초량 합산 정산' 카드를 일별 한눈에 표(금·월·화·수·목 · 날짜|총|미수|입금(계좌) · 행 클릭으로 그날 편집 · combSettle.day.<YYYY-MM-DD> · 두 팀 값 불러오기는 그날 하루치 · 전날 미수 가져오기) — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v34 로 올림
 *  - v35: 정산 탭 '배출신고서 (.hwpx)' — 검수·수정 미리보기 모달(장별 10건 인라인 수정 · 장별 합계 검산 · 주행거리 reportMileage.<날짜> 이월/당일 계산) + 원본 빈 양식 내장 클라이언트 .hwpx 내보내기(0원 · 서버/API 0건) — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v35 로 올림
 *  - v36: 팀별 연차·반차·조퇴·기타 표시(오버부킹 방지) — 팀 공유 저장 w.teamLeave.<날짜>(초량팀 t2.* 자동 분리 · 3-way 병합·백업 자동 포함) · 선택 날짜 추가/삭제 시트 · 가입자 칩(관리자 목록 캐시 있을 때만)+직접 입력 · 요일 칸 짧은 배지 1개 · 본문 맨 위 1줄 경고 배너 · 그날 접수 상한 capOverride(N/25건 · 마감 임박 · 초과 경고) · 정산 탭 서브 탭 4개(요약·송금·합산·신고서) — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v36 으로 올림
 *  - v37: PC·폴드 펼침(>=720px) 사용성 개선 — 접수 탭 ↔ 왼쪽 지도 연동(접수 날짜 핀 · 카드 클릭 → 핀 이동·강조·말풍선 · 카드 전체 클릭 수정 제거) · 접수 수정 버튼 큼직하게(수정 버튼만 모달) · 정산 탭 왼쪽 지도 숨김 + 2단 레이아웃(요약·송금·합산·신고서) · 버튼 눌림 애니메이션(순수 CSS · prefers-reduced-motion 존중) · 배출신고서 규격 7종 류 통일 — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v37 로 올림
 *  - v38: 지도 배율 유지한 채 핀 중심 이동 — 접수·수거 탭 카드/핀 클릭 시 확대해 둔 배율(zoom)은 그대로 두고 중심만 그 핀으로 이동(오프라인 centerMapOn · 실시간 카카오 panTo 만 호출 · setLevel 제거) — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v38 로 올림
 *  - v39: 금액 입력·저장 시 자동 수거 완료 — applyPriceCommand 에서 유효한 금액(> 0)을 저장했는데 아직 done 이 아니면 자동으로 done=true + doneAt 기록(이미 완료된 건의 doneAt 유지 · 0원/빈칸 저장은 자동 완료 안 함 · pp 무상 건·접수 탭 저장 제외) — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v39 로 올림
 *  - v40: 네이버지도 앱 바로 열기 — Android(PWA·APK)에서 [네이버지도 열기] 클릭 시 intent:// 로 네이버지도 앱(com.nhn.android.nmap)을 먼저 열고 앱이 없으면 S.browser_fallback_url(https://map.naver.com/...)로 폴백(iOS/PC는 기존 웹 URL 그대로) · APK AndroidManifest <queries> com.nhn.android.nmap 패키지 + MainActivity intent://·nmap:// 처리 — index.html·빌드 스크립트 변경, 캐시 정책 변경 없이 CACHE 이름만 v40 으로 올림
 *  - v41: 정산 → 요약 '금액 확인 필요 N건 ›' / '미입력 N건 ›' → 주간 점검 모달(날짜 · 구분(일반·제니스·아파트) · 주소/동호 · 물건 · 금액 · 사유 배지 · [이동] · [이상 없음]) · '이상 없음' 확인은 별도 키 w.priceAck.<id>(초량 t2.priceAck.<id>)에 그 가격을 저장해 경고에서 빼고 [다시 표시]로 되돌림 · 가격을 다른 의심 금액으로 바꾸면 경고가 다시 뜸 · 합계·정산 내보내기·클라우드 동기화는 그대로 · 배출신고서 임시저장(차량번호·인라인 수정 행·주행거리를 팀 스코프 동기화 키 w.reportDraft.<날짜>·w.reportMileage.<날짜>(초량 t2.*)에 저장 · 이전 로컬 키 reportMileage.<날짜> 범일팀 읽기 폴백 · [임시저장] · 복원 상태 표시 · [전날 불러오기] · [자동 추출로 되돌리기]는 임시저장도 삭제) — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v41 으로 올림
 *  - v42: 배출신고서 성명 자동 비움 — 비고가 계좌가 아닌 행(현금·카드·미정)은 자동 추출·임시저장 복원·미리보기 비고 변경·성명 입력·.hwpx 내보내기에서 성명을 빈칸으로(계좌 행은 그대로 · 원본 접수 데이터 불변) — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v42 로 올림
 *  - v43: iOS Safari 지도 핀치 확대(touchstart 2손가락 즉시 preventDefault · gesturestart/gesturechange 차단 · .kakaomap touch-action:none · 카카오 지도 SDK는 그대로) + [네이버지도 열기] iOS 앱 바로 열기(nmap://place·nmap://search · target/rel 없음 · iPadOS 포함) + 고정 아파트 팀·요일별 정리 — 수요일 고정 제니스(101~108동)는 범일팀 전용(초량팀은 제니스 없음·기존 t2.zenith* 데이터는 보존하고 숨김) · 초량팀은 수요일 고정 범양레우스(101~103동)·초량베스티움(101~107동), 목요일 고정 마리나G7(A·B동)·드메르(A·B동)를 가상 고정 아파트로 자동 표시(t2.aptMeta·t2.aptList 미사용 · 세대는 t2.aptUnit* 저장 · 문자 동 A/B 지원 · 고정 아파트는 설정·삭제 불가) — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v43 으로 올림
 *  - v44: 뒤로가기로 오버레이 닫기(전체화면 지도·시트/모달 — history.pushState/popstate · 화면 닫기 버튼은 history.back() · APK MainActivity.onBackPressed 는 window.__wasteHandleBack → history.back → popstate, 닫을 오버레이가 없으면 앱 종료) — index.html·빌드 스크립트 변경, 캐시 정책 변경 없이 CACHE 이름만 v44 로 올림
 *  - v45: 메인 두 번 뒤로가기 종료 토스트(APK MainActivity.onBackPressed · 2초 안에 두 번 누르면 종료 · 처음엔 Toast) · 구글지도 연속/구간 길찾기 버튼 제거 · 노트순에서는 순서 변경(드래그·번호 배지) 완전히 끄기 · 수거 카드 2줄 버튼 + 선택 카드 대비 · 푸시 3-way 병합에도 키별 시각 비교(오프라인 편집 덮어쓰기 방지) · 대한민국 공휴일(빨간날) 2026~2027 표시 전용(KR_HOLIDAYS · krHolidayName · 주간 날짜 칩·수거/접수 헤더·정산 일별 표 빨간 글씨 + 공휴일명 배지) — index.html·빌드 스크립트 변경, 캐시 정책 변경 없이 CACHE 이름만 v45 로 올림
 *  - v46: 전화 접수 오전/오후 집계 기점 16:20 — 한국 시각 전날 16:20~당일 11:59 = 오전(am), 당일 12:00~16:19 = 오후(pm) · 16:20 이후 전화는 다음날 오전으로 집계(receivedDayOf 하루 넘김 · receivedPeriodOf · tallyCount) · kstPeriodNow(12:00~16:19 만 pm) · callCreatedAtIso(같으면 지금 시각, 다르면 오늘 09:00/15:00) · iPhone/iPad 웹앱 핀치 줌은 지도에서만(viewport maximum-scale=1·user-scalable=no + document 레벨 gesturestart/gesturechange·2손가락 touchmove 가드 — 지도 밖이면 차단) — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v46 으로 올림
 *  - v47: 수거 탭 수정 창 이름 / 입금자명(efPayer) 칸 · 접수 탭 현금·카드·미정에서도 이름 입력 · 비송금 카드 '이름' 배지 · 좁은 화면(360~410px) 수거 카드 버튼 2줄 유지 — index.html 로컬 로직·CSS 변경(저장 키·동기화·캐시 정책 변경 없음), CACHE 이름만 v47 로 올림
 *  - v48: 배출신고서 물건없음(missing) 자동 제외 — reportRowsForDay 가 일반·제니스·추가 아파트 세대의 물건없음 건을 PP 무상과 같이 빼고 미리보기·합계·장 분할·.hwpx 에 반영 · 임시저장(reportDraft) 복원 시 지금 물건없음으로 바뀐 id 행 제외 · 미리보기 상단 '물건없음 N건 제외' 안내(0건이면 숨김) · 문자 버튼(sms:)을 전화 버튼이 나오는 모든 곳에 따로 추가(수거·접수·하단 지도 상세·전체화면 지도·제니스·추가아파트·검색·정산 송금 대조 · 번호 없으면 숨김) · 수거/접수 탭·검색·정산 집계·원본 w.* · t2.* 불변 — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v48 로 올림
 *  - v49: 저장된 배출신고서 목록·바로 공유·삭제(정산 → 신고서 카드 #settleReport — 현재 팀 reportDraft.<날짜> 최신순 · 열기 · 공유(.hwpx 즉시 조립 → Capacitor Share → navigator.share → 다운로드) · 삭제) + 휴대폰 시스템 글자 크기 확대 차단(html·body text-size-adjust:100% · APK MainActivity setTextZoom(100)) — index.html·빌드 스크립트 변경, 캐시 정책 변경 없이 CACHE 이름만 v49 로 올림
 *  - v50: 정산 → 송금 이전 주 미입금 알림 배너(선택 주간의 직전 주 -7일 미입금 1건 이상일 때만 — 누르면 이전 주 + 미입금 필터 + 요일 전체로 원탭 이동) + 요일별 필터 칩(전체 · 금 · 월 · 화 · 수 · 목 + 토·일은 송금 건이 있을 때만 자동 · 요일 선택 시 요약·상태 필터 건수·목록 재계산 · 주간 이동·팀 전환 시 전체로 초기화) — index.html 로컬 로직·CSS 변경(저장 키·동기화·캐시 정책 변경 없음), CACHE 이름만 v50 로 올림
 *  - v51: 정산 → 송금 요일별 필터 칩(#transferDayChips)을 #settleTransfer 카드에서 꺼내 #settleWeekBar 의 ‹ 이전 주 / 다음 주 › 바로 아래 줄로 이동(송금 서브 탭일 때만 · 요약·합산·신고서는 기존 주간 바 그대로 · 접수 탭 idaystrip 같은 가로 타일 · 서브 탭 전환 시 즉시 재렌더) — index.html 로컬 로직·CSS 변경(저장 키·동기화·캐시 정책 변경 없음), CACHE 이름만 v51 로 올림
 *  - v52: 팀별 송금 안내문자 양식(w.smsTemplate / 초량 t2.smsTemplate) + {금액} 자동 치환 안내문자 버튼(smsBodyHref Android ?body= / iOS &body= · 금액 저장 직후 토스트 액션 · 양식 없으면 설정 양식 칸으로 이동) + 금액 입력 실시간 천 단위 쉼표(배출신고서 금액 포함) — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v52 로 올림
 *  - v53: 송금 선택 시 입금자명 팝업(이름 없는 건에서만 — 전체화면 지도·금액 입력 시트 · 저장/건너뛰기 · v44 뒤로가기 1번으로 팝업만 닫기) + 버전 배지(헤더 제목 옆·로그인 게이트 하단·설정 맨 아래 — <meta name="app-version"> 자동 읽기) — index.html 로컬 로직·CSS 변경(저장 키·동기화·캐시 정책 변경 없음), CACHE 이름만 v53 로 올림
 *  - v80: 정산 → 송금 입금 확인 시간순 정렬 — 상태 필터 줄(#transferFilterChips) 바로 아래 작은 정렬 칩 줄(#transferSortChips · .transfersortchips · .tschip · data-transfer-sort · aria-pressed) `정렬` + `기본순` | `입금 최신순` | `입금 오래된순` · ui.transferSort = 'default'(기본값 · v79 정렬 그대로) | 'paid_desc' | 'paid_asc' (메모리 상태 · localStorage/서버 동기화 없음 · 화면 재렌더·입금 확인 체크 후 유지 · initIntake 초기화) · 정렬(settleTransferSortCompare · v79 transferPaidAt 그대로 사용 · transferPaidSortTime ms): 그룹 0 입금 확인 + 시각 있음(입금 최신순 = 최근 누른 순 내림차순 · 입금 오래된순 = 먼저 누른 순 오름차순) → 그룹 1 입금 확인(옛 완료 · 시각 없음) → 그룹 2 미입금 맨 아래(그룹 1·2 안은 기존 기본순 날짜→원래 순서) · 상태 필터·요일 칩과 함께 동작 · 입금 확인 클릭/해제 시 즉시 재배치 · 합계·이전 주 미입금 카드·미매칭 메모·마지막 입금 확인은 그대로 · 추가 SQL 0건 · index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v80 로 올림
 *  - v81: 짧은 아파트명 통일(한성기린·서린·동원드림·삼정) + 단일동(한성기린·삼정) 101동 숨김 + 추가 아파트 단일동 옵션 — APT_SHORT_NAMES · aptDisplayShortName · aptShortAddress · aptPlaceLabel/aptFullPlace/aptDupMsg/aptDongTitle singleDong 인자 · reportAptAddress/reportGeneralAddress/reportNormComplex · acValueOf/acRenderList · 접수·아파트 탭·수거·지도·검색·정산·안내문자·배출신고서(.hwp/.hwpx) 통일 · 추가 SQL 0건 · index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v81 로 올림
 *  - v82: 같은 건물 주소 «한 박스» 묶음 — 접수 탭(일반 접수 · renderIntakeList) + 수거 탭(노트순·동선순 · renderList)에서 addrGroupKeyOf 기준 같은 건물 주소 2건 이상을 .sameaddr-group 한 박스로(헤더 `📍 {대표 짧은 주소} · {N}건` + `수거 x/N` · 카드 개별 유지 · 1건짜리 일반 주소·아파트 카드·내 순서(수동)는 그대로 · 표시 전용 sameAddrGroupedHtml/sameAddrGroupLabel · 원본 데이터 순서 불변 · 추가 SQL 0건 · index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v82 로 올림)
 *  - v83: 주소 검색어 분리(acSplitBaseSuffix · acKakaoQueryOf) + 카카오 검색도 기본 주소(base)로 + 후보 선택 시 덧붙인 상세 보존(acPickIndex · acPickValueOf) + addrNormInfo 붙여쓴 접미어 보완(acRoadTokenParse · numSplit) + 배출신고서 아파트 주소 다중동 `101-1234` 형식(reportAptAddress · reportNormComplex · 제니스 보고서 행 · 부산시 동구 접두 제거) — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v83 으로 올림
 *  - v84: 메모·이름 입금자명 fallback(memoFallbackNameOf · payerFallbackNameOf · 송금 탭 [메모 이름 N건 입금자명으로 옮기기]) + payer 보존 5곳 · 금액 버튼 가독성 CSS · 전체화면 지도 아파트 동별 구분 헤더 + 물건없음 + 삭제 · 지번주소 원문 보존(acIsJibeonQuery · acPickIndex) · 정산 서브 탭 sessionStorage 유지(w.settleSubTab) · 송금 금액 검색(#transferAmtSearch) · 정렬 버튼 클릭 위임(button[data-transfer-sort]) 수정 — index.html 로컬 로직·스타일 변경, 캐시 정책 변경 없이 CACHE 이름만 v84 로 올림
 *  - v85: 송금 입금 확인 시각 밀리초 ISO(kstIsoNowMs · toggleTransferPaid·togglePrevUnpaidPaid) + 표시 초 단위(MM/DD HH:mm:ss) + iOS Safari 안전 정규식 파싱(transferPaidParseMs) + 미입금 필터 방금 입금 확인 행 유지·[되돌리기](ui.transferJustPaid · 방금 입금됨 배지) — index.html 로컬 로직·스타일 변경, 캐시 정책 변경 없이 CACHE 이름만 v85 로 올림
 *  - v86: 전체화면 지도 하단 일반 건 [수거 체크]+[물건없음] 한 줄(fsItemDoneRowHtml · .fsdonerow) + 상세 시트 드래그 핸들로 끌어내려 접기·다시 올리기(FS_SHEET · .fs-sheet-away/.fs-sheet-peek · peek 68px · transition transform .22s ease · 핀 선택 시 펼침 · 오프라인 SVG 높이 고정(눌린 지도는 가로 채우는 높이로 보정) + 실시간 카카오맵 relayout) — index.html 로컬 로직·스타일 변경, 캐시 정책 변경 없이 CACHE 이름만 v86 로 올림
 *  - v87: 전체화면 아파트 세대 목록 스크롤 위치 유지(FS_SCROLL · 같은 핀 재렌더 유지 · 다른 핀/전체화면 열고 닫기만 0) + 하단 상세 시트 컴팩트(한 화면에 금액 입력·결제 버튼까지 · .fsunits clamp(96px,16vh,180px) · v86 규칙 위에 덮어씀) + 아파트/제니스 패널 [네이버지도 열기]·[주소 복사] 제거(.maplinks #fsLinks 숨김) — index.html 로컬 로직·스타일 변경, 캐시 정책 변경 없이 CACHE 이름만 v87 로 올림
 *  - v88: 외상(미수) 전체 정보 표시 + 날짜·가격 수정 시 외상/수금 기록 동기화 — creditLogResolvedForDay 대조(옛 금액·날짜·중복 수금 기록 자동 제외) · creditSyncAfterItemEdit/creditRecordSnapshotOf(금액·날짜·메모 수정 → creditLog 즉시 갱신) · carryItemOverrides/creditLogRenameId(노트 원본 날짜 이동 시 상태·수금 기록 이관) · unpaidCreditRowHtml 전체 정보+[수정] · 정산 요약 외상 수금 상세 카드 · 수정 창 결제 방식에 외상 선택 — index.html 로컬 로직·스타일 변경, 캐시 정책 변경 없이 CACHE 이름만 v88 로 올림
 *  - v89: 외상 수금 = 받은 날의 일반 현금/카드 건으로 완전 전환 — creditConvertToPaidDay(노트 원본 moveBaseItemToDay 재사용 · 추가 항목 day 이동 · 제니스/아파트 세대는 수금일 일반 항목으로 전환) · creditPaid/creditPaidAt/creditLog 삭제 · 외상 수금 표시줄/상세/배지/칩 제거(creditPaidBadgeHtml · creditCollectedStripHtml · creditCollectedDetailHtml · settleCreditCollectedHtml) · creditLegacyMigrate(boot·setActiveTeam·refreshAfterImport 에서 v88 이하 creditPaid 잔존 건 자동 전환 · 멱등·결정적 id) — index.html 로컬 로직·스타일 변경, 캐시 정책 변경 없이 CACHE 이름만 v89 로 올림
 *  - v90: 금요일 아침마감 — 정산 요일 칩 `목` 바로 다음 `금아침` 칩(friCloseChipHtml · 요약·송금 요일 칩) · #settleMorning 패널(실시간 합계 · 미입금 송금 빠른 체크 · 일별 합계) · w.friClose.<주 시작일> 팀 스코프 스냅샷 저장·잠금(초 단위 savedAt · savedBy · memo · days · 추가 SQL 0건) · 마감 이후 변동 감지 배너 + [다시 저장] · [아침마감 복사] · [잠금 해제] · sessionStorage w.friCloseView/w.friCloseWeek 새로고침 고정 · 금요일 기본 주간 지난 주(금~목) — index.html 로컬 로직·스타일 변경, 캐시 정책 변경 없이 CACHE 이름만 v90 로 올림
 *  - v91: 정산 → 합산 탭에도 `목` 바로 다음 `금아침` 칩(#combDayChips · friCloseChipHtml combined · ✓ 배지) · 합산 아침마감 패널(#combFriPanel · 범일+초량 합산 총/미수/입금(계좌) · 팀별 아침마감 저장 여부 배지 저장됨/실시간) · w.combFriClose.<주 시작일> 팀 스코프 스냅샷 저장·잠금(team_state 동기화·백업 자동 · 추가 SQL 0건) · 변동 감지 배너 + [다시 저장] · [합산 아침마감 복사] · [잠금 해제](묘비) · sessionStorage w.combFriCloseView/w.combFriCloseWeek 새로고침 고정 · 다음 주 금요일 실제 건 미혼입 — index.html 로컬 로직·스타일 변경, 캐시 정책 변경 없이 CACHE 이름만 v91 로 올림
 *  - v92: 정산 → 합산 탭 `범일+초량 합산 정산` 일별 표의 `목` 바로 아래 `MM/DD (금아침)` 행(combFriDayRowHtml · 날짜|총|미수|입금(계좌) · 저장 전 — · 저장·잠금 🔒 · 저장만 ✓ · 선택 파란 테두리) · 행 클릭/상단 #combDayChips `금아침` 칩 = 같은 행 선택(선택 토큰 ui.combDay='fri:<주 시작일>') → 기존 일별 입력 폼 그대로(전날 총=목요일 총 · 송금액 0 · 미수=목요일까지 누적 미입금 송금 · [복사] · 저장·잠금 · 잠금 해제) · 저장 키 분리 w.combFriDay.<주 시작일>(초량 t2.combFriDay.*) + 옛 로컬 미러 combSettle.fri.<주 시작일> — combSettle.day.<날짜>/w.combDay.<날짜> 와 충돌 없음 · team_state 동기화·백업 자동 · 추가 SQL 0건 · v91 combFriClose 요약 패널 제거하고 일원화 · sessionStorage w.combFriRow 새로고침 고정 — index.html 로컬 로직·스타일 변경, 캐시 정책 변경 없이 CACHE 이름만 v92 로 올림
 *  - v93: 정산 → 합산 정규 금요일(`금`) `[전주 미수 가져오기]` — 전주 금아침 저장값(fri:<전주 시작일> · combFriSelKeyOf(settleWeekStartOf(prevTh)))의 현재 총 미수를 먼저 prev 칸에 넣고 · 없을 때만 전주 목요일 현재 총 미수로 폴백 · 둘 다 없으면 안내 · 토스트에 소스 이름(MM/DD (금아침) / MM/DD (목)) · 금요일 prev 라벨 `전주 이월 미수 (금아침 우선)` + 보조 `전주 금아침 저장값 우선 · 없으면 전주 목요일 현재 총 미수` · 금아침 행(fri:<주 시작일>)은 그 주간 목요일 총 · 월~목 직전 영업일 총 그대로 · 키·저장·추가 SQL 0건 변경 없음 — index.html 로컬 로직·스타일 변경, 캐시 정책 변경 없이 CACHE 이름만 v93 로 올림
 *  - v94: 메인탭(.modebar/.modebtn)·서브탭(.settlesubtabs/.settlesubtab · 접수 .ztab · 필터 .seg · .tagchip) 고대비 스타일(활성 = 진한 --key 채움 + 카드색 갭 링 + 외곽 링 + 그림자 + 900 · 비활성 = card 표면 + 1.5px 테두리) · 사용자 문구 `물건없음` → `수거취소` 전부 통일(내부 상태 키 w.status.<id>='missing' 그대로) · 수거 목록 맨 아래 `수거취소 N건` 전용 접이식 칸(#cancelWrap · 기본 펼침 · 0건 숨김 · 카드에 [수거취소 해제]/[삭제] · 일반 목록에서 분리 · 집계·지도·정산 변경 0) · 추가 SQL 0건 — index.html 로컬 로직·스타일 변경, 캐시 정책 변경 없이 CACHE 이름만 v94 로 올림
 *  - v95: 앱 안 자동 라이브 업데이트 — APK(Capacitor) MainActivity 가 https://localhost/index.html 요청을 live_web/index.html 로 서빙(같은 origin → localStorage 보존 · 내장 버전보다 새 version.txt 일 때만) · GitHub Pages version.json 확인 → 더 새 index.html 검증 후 교체 → 새 버전 배너 [지금 적용](location.reload) · APK 네이티브에서는 서비스 워커 등록 안 함 · index.html·빌드 스크립트 변경, 캐시 정책 변경 없이 CACHE 이름만 v95 로 올림
 *  - v79: 정산 → 송금 — 이전 주 미입금 카드(#prevUnpaidCard) + [입금 완료] 바로 체크 · 미매칭 입금 메모 바로 아래 · 송금 대조 제목 위 앰버 테두리 카드 `⏳ 이전 주 미입금 N건 · X원` · 현재 주간 시작일(금요일)보다 이전 날짜 전체를 v68 누적 스캔(settleDataDayKeysForCum · 팀 격리 w./t2.)으로 모아 순수 계좌이체(transfer) 미입금(!transferPaid · PP 무상·외상 제외 · 금액 > 0 또는 입금 확인)만 최근 → 오래된 날짜 순으로 표시 · 0건이면 카드 숨김 · 이번 주 요약·요일 칩 합계에는 섞지 않음(카드에 별도 합계) · 요일 필터와 무관하게 항상 표시 · 각 행 날짜 · 이름(payer·note) · 금액 · 주소/품목 · [이름](#payerPop 재사용) · [입금 완료](data-prev-paid → 기존 K.transferPaid(id)='1' 그대로 저장 · 추가 SQL 0건) · 누르면 즉시 목록·건수·금액이 줄고 합산 정산 누적 미수도 감소 · 토스트 `입금 완료로 표시했어요` + `되돌리기`(#toastAct · 4초) — ⑥ 배출신고서 reportGeneralAddress(addrRaw, memoRaw) — 메모 글자가 주소로 새어 들어가던 버그 수정: 메모(`2동 앞에 둠` · `101호 옆` · `빌라 입구` · `아름빌106동701`)가 REPORT_COMPLEX_RE · \d+\s*(동|호) 에 걸려도 memo.split('·').pop() 으로 도로명 주소를 덮어쓰던 블록 제거 — 메모는 신고서 주소로 절대 끌어오지 않고 주소 칸의 도로명 + 괄호 안 단지명만 사용 · ⑦ 접수·수거 입력 창의 `수거 날짜` 선택칸을 폼 맨 위(주소/동 칸보다 위)로 이동 — #iaDate(openIntakeAdd: 새 접수 · 수거 [직접 추가]) · #ieDate(intakeEditBodyHtml: 접수 수정) · #zeDate(openZenithEdit: 제니스 수정) 3곳(수거 날짜 칸이 있는 창만 · 제니스 새 접수 · 아파트 세대 추가/수정에는 날짜 칸이 없어 그대로) · v70 나머지 입력 순서(주소/동·호수 → 버릴 물건 → 메모 → 일반/PP → 결제·이름·금액 → 전화번호 → 접수 구분·오전/오후)는 그대로 · ⑧ 입금 확인 누른 시각 — 별도 키 K.transferPaidAt(id)=`w.transferPaidAt.<id>`(초량 t2.* 자동 · KST ISO · 해제 시 삭제 · 추가 SQL 0건 · 기존 transferPaid 키 그대로) · `입금 확인`/`입금 완료` 누르면 지금 시각 저장 → 송금 탭 입금 확인 행 · 입금 확인 칩 옆에 `입금 MM/DD HH:MM`(.tpaidat · fmtShortDateTime) 표시 · 해제하면 시각 삭제 · 다시 체크하면 새 시각 · transferPaidAt 없는 옛 입금 완료 건은 표시 안 함 · settleCumDayKeysForTeam 정규식에 transferPaidAt 포함 · index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v79 로 올림
 *  - v78: 아파트 경비실 · 관리실 접수 (동·호수 없이 바로 접수) — 범일팀·초량팀 전체 아파트(두산위브더제니스 · 고정 아파트 전체 · 추가 아파트) 공통 · 동 선택 칩 줄 맨 앞 [경비실] · [관리실] 원터치 칩(접수 탭 아파트 새 접수 · 아파트 수정 · 제니스 새 접수 · 제니스 수정) · 선택하면 호수 입력칸을 숨기고 비활성화해 호수 없이 바로 저장(예전 숫자 호수 검증 우회) · 저장 구조 100% 호환(추가 SQL 0건 · dong '경비실'/'관리실' 문자열 + ho '' · 기존 숫자/문자 동 세대 그대로) · aptDongCompare 정렬은 경비실 → 관리실 → 숫자 동 → 문자 동(맨 앞 · startDong~endDong 범위 계산에 섞이지 않음) · 표시 라벨 헬퍼(aptPlaceLabel · aptUnitShortLabel · aptFullPlace · zenithFullPlace · aptDongTitle · aptDupMsg)로 아파트 세대 목록/카드 · 수거 탭 요약 · 전체화면 시트 · 중복 안내 · 정산 · 안내문자 · 검색 · 가격/전화 시트 · 배출신고서(.hwp/.hwpx)까지 통일 — '경비실동' · '관리실동' · '경비실동 호' 깨짐 0 · 수정 창에서 일반 세대 ↔ 경비실 ↔ 관리실 상호 전환 — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v78 로 올림
 *  - v77: 웹(PWA) 메인 화면 두 번 뒤로가기 종료 토스트 — v45 두 번 뒤로가기 종료(2초 · "뒤로 버튼을 한 번 더 누르면 종료돼요")가 APK MainActivity.onBackPressed() 에만 있어 웹/PWA(standalone · 모바일 브라우저)에서는 1번 만에 앱이 나가던 문제 → APK(Capacitor 네이티브: window.Capacitor.isNativePlatform())에서는 기존 MainActivity 가 담당하므로 웹 가드 미활성 · 웹/PWA 에서만 첫 사용자 활성화(pointerdown·touchstart·mousedown·click·keydown) 뒤 메인 화면(열린 오버레이 없음)에 history 엔트리 { wasteExitGuard: 1 } 를 딱 1개 유지(WEB_EXIT.armed · 중복 push 금지) · 뒤로가기 1회 → popstate 시 닫을 오버레이(payerpop·confirm·sheet·mapFull)가 없으면 2초 이내 재입력(now - lastWebBackAt < 2000)은 가드 재-push 없이 그대로 뒤로가기/종료 허용 · 처음(또는 2초 초과)이면 lastWebBackAt = now · toast('뒤로 버튼을 한 번 더 누르면 종료돼요') · 가드 1개 다시 push 로 머무름 · 오버레이가 열려 있으면 v44 그대로 가장 위 오버레이부터 1겹씩 닫고 lastWebBackAt = 0 초기화 · 새로고침 후 현재 기록이 가드면 그대로 1개 유지 · toggleAptUnitDone() 현금/카드·미정 세대 payer 보존(PP 무상 제외) — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v77 로 올림
 *  - v76: 전체화면 지도 내 순서일 때 주소 옆 번호 배지(#fsNum) 탭 → 순서 변경 시트(openSeqSheet 재사용) — 수거 탭 정렬이 내 순서(ui.sort === 'mine' · 카드 data-seq-move 활성 조건)이고 선택 핀이 번호 있는 순서 변경 대상(일반 건·아파트)일 때 #fsNum 에 data-seq-move=<id> · role=button · title · aria-label + .seqarm 힌트(파랑 링 · 작은 ▾ · 커서/탭 피드백 · ::before 44px 탭 영역) · 노트순·동선순에서는 data-seq-move 없이 단순 표시 배지(탭 무반응) · 시트는 .sheet z-index 50 > .mapfs 45 · .scrim(mapfs-open) 46 위에 뜨고 닫기·이동 후에도 전체화면 유지 · 이동 완료 시 applySeqMove→renderDay({skipMap:true}) 로 핀 번호·오프라인 SVG/카카오 경로선·#fsNum·목록 순서 즉시 갱신 · 카카오 fitSig 를 좌표 정렬 문자열로 바꿔 순서 변경만으로는 바운드 재맞춤(줌 점프) 0 · 키보드 Enter/Space 지원 — index.html 로컬 로직·CSS 변경, 캐시 정책 변경 없이 CACHE 이름만 v76 로 올림
 *  - v75: 팀별 담당구역(TEAM_AREA) 경계를 SGIS 2025년 2분기 공식 원본 SHP(기준일 2025-06-30 · 공공데이터포털 「국가데이터처_SGIS 행정구역 통계 및 경계_20250630」 · 이용허락범위 제한 없음 · 동구 12개 동 5,543점 · EPSG:4326)으로 교체 — v74 의 vuski/admdongkor ver20261001 공개본(375점 · v74 와 좌표 100% 동일한 226개 고유점)은 도로·곡선이 직선으로 뭉개져 있어 교체 · 단순화 없이 unary_union + set_precision(1e-6 ≈ 0.1m) → 범일팀 1,054점(4.601 km²) · 초량팀 724점(5.512 km²) · 북항 재개발 1단계(부산항국제여객터미널 일대)가 초량3동에 포함(초량3동 1.263 → 1.819 km²) · 구조(반시계 바깥 사각형 + 시계 방향 팀 구멍)·구역 토글·경로선 미수거만 연결은 v74 그대로 — index.html 로컬 데이터 변경, 캐시 정책 변경 없이 CACHE 이름만 v75 로 올림
 *  - v74: ① 팀별 담당구역(동구 12개 행정동 합집합 · SGIS 2026-10-01 vuski/admdongkor CC BY 4.0) 밖 지도 음영 — 범일팀(범일1·2·5동+좌천동+수정5동) · 초량팀(초량1·2·3·6동+수정1·2·4동) 구역만 뚫고 나머지 반투명 슬레이트(#1E293B 24%) · 오프라인 SVG evenodd path + 카카오 Polygon path:[바깥 사각형, 팀 구역(시계 방향 구멍)] · 경계선 2px 팀 색 · zIndex 0(핀·경로선·내 위치 아래) · clickable:false · 팀 전환 즉시 갱신 · [구역] 토글 칩(기본 ON · 끄면 w.cfg.areaShadeOff='1' 기기 로컬) ② 경로선은 미수거(status none)만 순서대로 이어 그린다 — 수거 완료·물건없음은 핀·번호 그대로 두고 선에서만 제외(남은 곳 1곳 이하면 선 없음 · 동선순·내 순서·노트순 동일 · 핀 바운드/핀 번호 불변 · 완료 체크·해제 즉시 재계산) — index.html 로컬 로직·CSS 변경, 캐시 정책 변경 없이 CACHE 이름만 v74 로 올림
 *  - v73: ① 새 접수 같은 주소 알림 표시 — openIntakeAdd(접수 탭 새 접수 · 수거 탭 [직접 추가])·openIntakeEdit 주소 입력칸 바로 아래(버릴 물건 위) 연파랑 안내 박스(#iaAddrHist · #ieAddrHist · 평소 hidden 공간 0) · 입력·자동완성 선택·초기 열기 즉시 갱신 · `ℹ️ 같은 주소 등록 내역 N건 있어요 (접수 계속 가능)` + 최신/예정순 최대 3건 + `외 N건 더` · 같은 건물 주소 정규화(addrNormInfo — 부산/동구 접두·괄호 구두점 정리 · 도로명+건물번호 키 · 도로명만이면 미표시) · 활성 팀 데이터만 · 숨김·삭제 제외 · id 중복 제거 · 수정 중 자기 자신 제외 · 저장 버튼 비활성화·확인창 없음(표시 전용) ② 수거 탭 목록 같은 주소 자동 묶음(groupSameAddrOrder) — 노트순·동선순에서 같은 건물 주소 2건 이상을 첫 등장 위치에 나란히 배치(다른 주소 상대 순서 유지 · seqNo·지도 핀 번호 일치 · 카드·중복 배지·제니스/아파트 묶음 카드 그대로 · 저장 데이터 w.order 불변) · 수동 정렬('내 순서')은 그대로 존중 ③ 초량팀 전용 고정 약어(TEAM_ABBR.choryang.aliases · ADDR_DICT 건물 2곳 내장 좌표) `변기집`→`부산 동구 수정남로 25-6` · `액자공장`→`부산 동구 수정공원로12번길 6` — 초량팀에서만 자동완성·치환·최상단(정확 약어 118점) · 범일팀 미매칭 — index.html 로컬 로직·CSS 변경, 캐시 정책 변경 없이 CACHE 이름만 v73 로 올림
 *  - v72: 정산 → 합산 정산 잠금 해제 — 잠긴 화면 하단(③ 계좌에 있어야 할 돈 바로 아래) `[🔓 잠금 해제]`(보조 · 연회색 테두리 버튼 · 높이 52px · 큰글씨 56px) + `[✏️ 수정]`(기존 파란 강조) 가로 2칸 · 누르면 공용 확인창 `YYYY-MM-DD 합산 정산 잠금을 해제할까요?`([취소]/[잠금 해제] · 비위험 primary · Esc·바깥 탭·뒤로가기 = 취소 → 잠금 유지) · 확정하면 기존 팀 스코프 레코드 w.combDay.<날짜>/t2.combDay.<날짜> 에서 locked·savedAt 만 빼고 6칸 숫자는 그대로 둔 채 updatedAt 갱신(team_state 3-way 동기화 · JSON 백업 · 일일 자동 백업 자동 포함 · 추가 SQL 0건) → 즉시 미저장(열림) 화면(🔒 저장됨 배지 사라짐 · 입력칸 6개 활성 · 불러오기/가져오기/초기화·[💾 저장] 다시 표시 · 토스트 `잠금을 해제했어요 · 미저장 상태`) · 다른 날짜 이동·앱 재시작·동기화 후에도 해제 상태 유지 · 해제 후 불러오기·초기화·다시 [💾 저장] 재잠금 정상 · v71 [✏️ 수정] 2중 확인·[초기화] 확인창·계산 공식·다른 탭 불변 — index.html 로컬 로직·CSS 변경, 캐시 정책 변경 없이 CACHE 이름만 v72 로 올림
 *  - v71: 정산 → 합산 정산 저장 · 잠금 · 수정 2중 확인 — ① 하단(③ 계좌에 있어야 할 돈 바로 아래) [💾 저장] 버튼(높이 52px · 큰글씨 56px) · 저장하면 레코드 w.combDay.<날짜>/t2.combDay.<날짜> 에 locked:true · savedAt(KST ISO) 를 함께 저장하고 🔒 잠금(추가 SQL 0건 · team_state 3-way 동기화 · JSON 백업 · 일일 자동 백업 자동 포함) · ② 잠긴 날짜는 상단 `🔒 저장됨 (MM/DD HH:MM)` 배지 · 입력칸 6개 disabled(선명한 숫자 유지 · 키보드 안 뜸) · [두 팀 값 불러오기]·[전날 총 가져오기]·[초기화] 숨김 · 하단 [✏️ 수정] 버튼만 · 다른 날짜 이동·앱 재시작·동기화 후에도 잠금 유지(v70 이전 저장값은 잠그지 않고 열림 유지 — [💾 저장]으로 잠금) · ③ [✏️ 수정] → 1차 확인 모달 `YYYY-MM-DD 합산 정산을 수정하시겠습니까?`([취소]/[수정하기]) → 같은 화면에서 잠금 해제 + 주황 `✏️ 수정 중` 배지 + 수정 전 스냅샷 · 하단 [취소](스토리지 무변경 · 원래 저장값 그대로 잠금)/[💾 저장] · 수정 중 [💾 저장] → 2차 확인 모달 `정말 이대로 저장하시겠습니까?` + 전/후 비교 요약(예: 전날 총: 820,000 → 850,000 · askConfirm diff 확장 · [다시 확인]/[저장 확정]) → [저장 확정] 시 저장 + savedAt 갱신 + 다시 잠금 · 변경 없으면 바로 다시 잠금 + 안내 토스트 · ④ [초기화] 확인창 `YYYY-MM-DD 합산 정산을 초기화할까요?`(danger) · 빈 값 저장 차단 · 계산 공식·이전 날짜 참조 로직 그대로 — index.html 로컬 로직·CSS 변경, 캐시 정책 변경 없이 CACHE 이름만 v71 로 올림
 *  - v70: ① 수거 카드 결제 배지 즉시 반영 — payBadgeKind(v) 로 payMethod(현금/카드/송금/외상 확정)를 payType 보다 우선(수정 모달·금액 입력에서 송금으로 바꾸면 파란 `송금 · 이름` 배지 · 중복 `이름 · ○○`·`당일 전화 · 현금/카드` 제거 · 송금→현금/카드면 파란 송금 배지 제거 · 외상은 외상 배지만 · PP 무상은 배지 없음 · payMethod 없으면 기존 payType 그대로) · 제니스·아파트 세대·검색 payBadgeHtml payType 가드 제거 · intakeStats payMethod 우선 · ② 접수 추가·수정(#ia*·#ie*) · 제니스/아파트 세대 추가·수정(#zenith*·#ze*·#apt*·#aue*) 입력 순서 통일(주소·동호수 → 버릴 물건 → 메모 → 일반/PP 태그 토글 → 결제 방식 가로 2칸 · 이름/입금자명 · 금액 → 전화번호 → 접수 구분 · 전화 오전·오후 · 수거 날짜 · PP 선택 시 결제·이름·금액 숨김 · 제니스/아파트 세대 tag pp 지원) · ③ 수거 탭 [직접 추가](#btnAdd)가 접수 탭과 같은 접수 추가 창(openIntakeAdd('pickup') · 기본 날짜 = 수거 탭 선택 날짜 · 저장 후 수거 목록·지도 핀·건수 즉시 갱신) — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v70 로 올림
 *  - v69: ① 정산 → 송금 `미매칭 입금 메모` sticky 1줄 접힘 바(#unmatchedMemoBar · position:sticky;top:0 · `📝 미매칭 입금 메모 N건 ▾` · 펼침 입력+[추가] · [✓ 확인]/[× 삭제] · w.unmatchedPayMemos/t2.unmatchedPayMemos) · ② 마지막 입금 확인 메모(#lastPaidBar) 요일 칩별 정확 표시(선택 날짜 === savedDay 입력칸 · 다음 영업일 `이전 입금 확인: name` · 다른 날짜 빈칸) · ③ 배출신고서 [차량 문제 ▾] 점검항목 1~6번 개별 입력(REPORT.checkIssues · 임시저장/복원/공유 · .hwp/.hwpx 마지막 장에만 문제 글자 9pt·앞 장 빈칸·정상 행 ○ · HWP5 PARA_LINE_SEG 재계산) · ④ 배출신고서 본표 주소 칸(열 0) 가운데 정렬(paraShape 13 / paraPr 13 · 모든 장) · ⑤ 범일팀 전용 고정 아파트 BEOMIL_FIXED_APTS(화: 좌천서린·한성기린 / 목: 삼정·한성기린·미라주 · 미라주 103동 뒤 줄바꿈) — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v69 로 올림
 *  - v68: 정산 → 송금 정리 — 송금 탭에서 외상 완전 분리(순수 계좌이체 건만 표시 · 외상 요약 칩/행/이전 주 배너 외상/요일 칩·상태 필터 외상 건수/하단 외상 수금 안내 제거 · 수거 탭 #unpaidCreditBar · 정산 → 요약의 외상/외상 수금 칩 · 외부 문서 외상 0회는 유지) · 송금 건 카드 보조 줄 `이름` 버튼과 입금자명 배지 탭으로 기존 #payerPop 재사용(현재 payer 또는 note 미리 채움 · 빈칸 저장 시 payer 삭제 · 저장 즉시 송금 탭 재렌더 + 토스트 · setItemPayer/setPayerForKind 경로 그대로 · v44 뒤로가기 payerpop 유지) · 배출신고서 차량 점검 ○ 모든 장 표시(reportBuildHwpBytes/reportBuildHwpxBytes checkOk → 모든 장 점검결과 6칸 ○ · 미체크 바이트 동일 · 안내 모든 장 점검결과 ○ 표시) · 합산 정산 누적 미수 누락 수정(settleCumDayKeysForTeam 팀 프리픽스 물리 키 직접 스캔 + 범일 BASE_DAYS 날짜 포함 + 항목별 키 id→날짜 역추적 · combTeamUnpaidUpTo 순수 송금 미입금만 · 안내 `미수(그날까지 누적 · 미입금 송금만)`) — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v68 로 올림
 *  - v67: 배출신고서 차량번호 팀별 기본값 — 팀 스코프 키 w.reportVehicle(초량 t2.reportVehicle · reportVehicleLoad/reportVehicleSave/reportVehicleDefaultForTeam) · 범일 미저장 시 기존 2452 / 초량 미저장 시 빈칸 · #rptVehicle input 즉시 저장(임시저장 없이 모든 날짜·재열기·내보내기·자동 추출로 되돌리기 유지) · reportDraftLoad/Save·reportBuildDoc·reportApplyDay·reportResetRows 모두 팀 기본값 사용 · 초량 드래프트에 남은 범일 2452 정리 — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v67 로 올림
 *  - v66: 정산 → 요약 요일별·전체 필터 칩(#summaryDayChips · v51 송금 요일 칩과 같은 .tdchip 가로 타일 · 평일 5일 + 주말은 정산 건수/외상 수금·이동 기록이 있을 때만 · 공휴일 빨간 글씨 · 날짜 선택 시 합계 카드·일별 행 하이라이트·점검 모달·정산 복사 하루치 · 0건 토·일 행/칩 제거) + 정산 → 송금 상단 '마지막 입금 확인' 메모(#lastPaidBar · w.lastPaidMemo / 초량 t2.lastPaidMemo = { name, savedDay } · 당일 입력칸 · 다음 영업일에 `이전 입금 확인: 이름` · 그 이후 자동 숨김 · [저장]/[지우기]) — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v66 으로 올림
 *  - v65: 초량팀 배출신고서(.hwp/.hwpx) 하단 문구 팀별 구분 — 원본 양식 합계표 왼쪽 칸(0,0)의 `범일, 좌천동 대형폐기물`(13자)을 초량팀은 `초량, 수정동 대형폐기물`(같은 13자 · 원본 쉼표·띄어쓰기 `, ` 그대로)로 치환(1장~N장 모든 페이지 · .hwp reportHwpFillBlocks block7 셀(0,0) reportHwpSetCellText + PrvText 미리보기 스트림 reportHwpSwapFooterPrv · .hwpx reportBuildSectionXml els[7] `<hp:t>` 치환 · 모달 내보내기·저장된 신고서 공유 자동 적용) · 범일팀은 원본 그대로(바이트 회귀 0) — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v65 로 올림
 *  - v64: 접수 탭 일반·추가 카드(intakeRowHtml)에도 `안내문자` 버튼 추가 — `.irowmid` 전화번호 줄(전화 링크 + `문자` 버튼 옆)에 `smsGuideBtnHtml('item', v, v.address)` · v52 노출 조건(전화번호 있음 + 계좌이체 송금 + 금액 > 0 + PP 무상 아님)과 `[data-sms-guide]` → `openSmsGuide` 클릭 위임 그대로 재사용 · 현금·카드·외상·금액 0·번호 미입력·PP 는 미노출 · zenithRowHtml·aptUnitRowHtml 기존 버튼·수거 카드 안내문자 그대로 · 추가 SQL 0건 — index.html 로컬 로직·CSS 변경, 캐시 정책 변경 없이 CACHE 이름만 v64 로 올림
 *  - v63: 미수 외상 다른 날 수거 탭 상단 지속 표시 — 수거 탭 날짜 칩·공휴일/연차 배너 바로 아래 #unpaidCreditWrap / #unpaidCreditBar(수금 전 미수 외상이 있고 원래 수거일 < 보고 있는 날짜일 때만 · 0건 숨김 · 접힘 1줄 `⚠ 이전 미수 외상 N건 · X원 ▾` + [송금 탭 ›] · 펼치면 건별 M/D·주소·이름·품목·금액 + [전화]/[문자] + [현금]/[카드] v62 collectCreditItem 그대로 · 받은 날(paidDay) 당일 배너에서 사라지고 그날 외상 수금 표시줄에만 · 다음날부터 배너·표시줄 모두 없음 · 물건없음·숨김·PP 제외 · 제니스·추가 아파트 세대 포함 · 외부 문서/출력물에 `외상` 금지 — 배출신고서 미리보기 `미수금 N건 제외` · 정산 복사 `미수` — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v63 으로 올림)
 *  - v62: 외상(후불) — 결제 방법에 `외상`(payMethod 'credit') 추가(가격 입력 시트·전체화면 지도 카드·수거 수정 모달 — 평소 수거 카드 새 버튼 0개) · 외상 건만 주황 `외상` 배지 + `외상 15,000원` 주황 가격 필 · 정산 → 송금 탭에 외상 건 함께 노출(주황 `외상 N건 · X원` 요약 칩 · 전체/미입금 목록·건수 · 이전 주 배너 · 요일 칩) · 외상 행 수금 버튼 [현금]/[카드] 딱 2개 — 누른 날(KST 오늘)을 paidDay(w.creditPaid.<id>)·paidAt(w.creditPaidAt.<id>)에 기록, 그 날 받은 목록 w.creditLog.<수금일> · 수금일 화면에 `외상 수금 N건 · X원 (현금/카드) · 원래 수거일 M/D` 표시줄·수금일 정산 현금/카드 합계에 자동 포함(원래 수거일 정산 합계에서는 빠짐 · 원래 수거일 카드는 `M/D 수금` 초록 배지) · 미수 외상은 합산 정산 미수(누적)에만 포함(계좌 송금액과 분리) · 배출신고서는 미수 외상 제외(수금하면 원래 수거일 현금/카드로 포함) — index.html 로컬 로직·CSS 변경,  ; 초량팀 월·수요일 고정 아파트 협성휴포레부산진역아파트(협성휴포레 · 101~104동 · 중앙대로 357 · key hyeopseong_huefore · 초량팀 전용) 추가 — 추가 SQL 0건, 캐시 정책 변경 없이 CACHE 이름만 v62 로 올림
 *  - v61: ① .hwp 다중 페이지 끝 표시(IS_LAST, nChars 0x80000000) 버그 수정 — 마지막 장 마지막 최상위 문단만 1, 나머지 lv=0 PARA_HEADER 는 0 (한컴오피스 iOS 뷰어에서 여러 장 .hwp 가 1장만 보이던 문제 · 1장 문서는 바이트 동일) ② 로그인 게이트 회원가입 모드 비밀번호 확인(#gatePw2Field / #gatePw2 · 로그인 모드 숨김 · 불일치 시 회원가입 요청 차단 + 안내 + 확인 칸 포커스) — index.html 로컬 로직·CSS 변경, 캐시 정책 변경 없이 CACHE 이름만 v61 로 올림
 *  - v60: 배출신고서 첫 장 점검결과 ○ 체크 — 모달 차량번호·주행거리 카드 안 단일 체크 토글(기본 미체크 · 임시저장/복원/공유 반영) · 첫 장(pageIdx 0)이고 체크일 때만 하단 점검표 점검결과 6칸 ○(가운데 정렬 · 원본 글자 크기 10pt) · .hwp·.hwpx 동일 · 2장부터 빈칸 · 추가 SQL 0건 — index.html 로컬 로직·CSS 변경, 캐시 정책 변경 없이 CACHE 이름만 v60 로 올림
 *  - v59: 한글(.hwp) 배출신고서 — 구버전 한글(2010 등)에서도 열리는 HWP5(.hwp) 내보내기(원본 .hwp 템플릿 OLE2/CFB 재조립 · 클라이언트 JS만 · raw deflate 저장 블록) · 기본 버튼 한글(.hwp) 내보내기 + 보조 신형(.hwpx) · 파일명 대형폐기물_배출신고서_<범일|초량>_YYYY-MM-DD.hwp(.hwpx) · 저장된 신고서 공유 .hwp 기본 — index.html 로컬 로직·CSS 변경, 캐시 정책 변경 없이 CACHE 이름만 v59 로 올림
 *  - v58: 최상단 공지 배너(자동 마키) + 관리자 공지 ON/OFF 토글 — 공지(is_notice=true) body 끝 ASCII 마커 [[TOPBANNER:1]] / [[TOPBANNER:1|배너 문구]] · #updateBanner 바로 아래/<header> 위 슬림 배너(짧으면 고정 · 넘치면 왼쪽으로 천천히 흐르는 무한 마키 ~42px/s · hover/focus 일시정지 · prefers-reduced-motion 존중) · 배너 탭 → 공지 상세 · × → 그 버전(id|updated_at)만 w.cfg.noticeBannerClosed.<uid> 에 기록해 숨김(수정·새 공지면 재표시) · 작성/수정 폼 `📢 상단 배너로 띄우기` + `배너 문구(선택 · 비우면 제목)` · 상세 [배너 켜기/끄기] 원탭 · 목록 `상단` 배지 · 추가 SQL 0건(board_posts RLS 그대로) · 로그인/복귀 시 is_notice=eq.true 경량 GET 1회 — index.html 로컬 로직·CSS 변경, 캐시 정책 변경 없이 CACHE 이름만 v58 로 올림
 *  - v57: 실화면 점검 8건 일괄 수정 — 누락된 SVG symbol 3종(#glyph-check·#glyph-chevron-down·#glyph-plus) 추가 · 전체화면 실시간 지도 © OpenStreetMap 숨김 · 411~439px(412dp)에서도 수거 카드 보조 버튼 5개 한 줄(2줄) · 접수 탭 문자 카드 문의 0 중복 제거·좌우 카드 높이 균형 · 정산→합산 서브탭 상단 배너 중립 안내(두 팀 공용) · 지도 아래 안내문 한 줄+[도움말 ?] 토글(w.cfg.mapHintOpen) · 카카오 실시간 지도 겹치는 핀 결정적 나선형 소폭 펼침(최대 14px · 선택 핀 고정 · idle 재계산) + 15m 이내 근접 좌표 보정 · 전체화면 [수거 체크] 미체크 테두리+빈 체크박스 아이콘 — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v57 으로 올림
 *  - v56: 합산 정산 서버 동기화 + 전체 미수 불러오기 — 일별 합산 정산을 팀 스코프 동기화 키 w.combDay.<날짜> / t2.combDay.<날짜>(updatedAt 최신값 선택 · 옛 combSettle.day.<날짜> 폴백 · team_state 3-way 병합·백업 자동 포함 · 추가 SQL 0건)로 저장 · combCanEdit() 는 72시간 오프라인 잠금만 체크(다른 팀 화면에서도 수정·불러오기·초기화) · [두 팀 값 불러오기]는 송금액=그날 하루치 / 미수=선택한 날 포함 그 이전 전체 누적(day <= selectedDay) — index.html 로컬 로직 변경, 캐시 정책 변경 없이 CACHE 이름만 v56 으로 올림
 *  - v55: 수거 카드 `당일 추가` 배지 조건을 실제 KST 달력 날짜 기준으로 수정(등록일 createdAt == 수거일 day 일 때만 · isSameDayAdded · 내부 v.added 는 그대로) + 수거 카드 메타 줄 전화번호 한 줄 고정(.meta .phone nowrap · 앞의 · 와 함께 phonepair) + 지도 상세 카드(#mapNum)·전체화면 지도(#fsNum) 선택 핀 번호 배지 + 선택 핀 파랑(#2563EB) + 흰 테두리·파랑 링·최상단 z-order 강조 — index.html 로컬 로직·CSS 변경(저장 키·동기화·캐시 정책 변경 없음), CACHE 이름만 v55 로 올림
 *  - v54: 가져오기 안전장치 + 이중 일일 자동 백업 — ① 일반 백업 시트 가져오기는 병합 전용 · 기본 현재 팀만(전체(통합)·덮어쓰기는 🔒 관리자 → 비상 전체 가져오기 · 실행 전 빨간 확인 창) · 파일 팀 불일치 자동 감지 확인 모달 · ② 모든 가져오기/자동 백업 복구 직전 local.undoBackup 자동 저장 + [방금 전으로 되돌리기] · ③ 내 폰 일일 자동 백업(local.dailyBackup.<KST 날짜> · 앱 실행 시 하루 1회 자동 · 최신 14일 보관 · w.* · t2.* 아님 → 동기화·백업 제외) · ④ 서버 일일 자동 백업(Supabase pg_cron 매일 08:00 KST = '0 23 * * *' UTC · daily_backup_setup.sql 1회 실행 · 14일 보관 자동 삭제) · ⑤ 🔒 관리자 → 자동 백업 복구([내 폰]/[서버] 목록 · [복구] 전체/범일만/초량만 · [지금 백업]) — index.html 로컬 로직·CSS·supabase/daily_backup_setup.sql 추가(저장 키 w.* · t2.* 변경 없음), CACHE 이름만 v54 로 올림
 *  - 버전을 올릴 때 CACHE 이름의 v54 를 바꾸거나, index.html 의 sw.js 등록에 ?v= 를 붙여 갱신
 */
var CACHE = 'donggu-waste-pickup-v95';
var PRECACHE = [
  './',
  './index.html',
  './manifest.json',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/icon-512-maskable.png',
  './icons/apple-touch-icon.png'
];

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(CACHE).then(function (cache) {
      return cache.addAll(PRECACHE);
    }).then(function () {
      return self.skipWaiting();
    })
  );
});

/* v18: 배너의 [지금 새로고침] → 새 SW 에게 즉시 활성화 요청 */
self.addEventListener('message', function (event) {
  if (event && event.data && event.data.type === 'SKIP_WAITING') {
    self.skipWaiting();
  }
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.filter(function (k) {
        return k.indexOf('donggu-waste-pickup-') === 0 && k !== CACHE;
      }).map(function (k) {
        return caches.delete(k);
      }));
    }).then(function () {
      return self.clients.claim();
    })
  );
});

self.addEventListener('fetch', function (event) {
  var req = event.request;
  if (req.method !== 'GET') return;

  var url;
  try { url = new URL(req.url); } catch (e) { return; }
  /* Supabase 클라우드 동기화(*.supabase.co) 요청은 캐시하지 않고 네트워크로 그대로 통과 */
  if (/(^|\.)supabase\.co$/i.test(url.hostname)) return;
  if (url.origin !== self.location.origin) return; /* 외부 API·지도 임베드는 캐시하지 않음 */
  /* v18: version.json 은 항상 최신 원격 버전을 확인해야 하므로 캐시하지 않고 그대로 통과 */
  if (/(^|\/)version\.json$/i.test(url.pathname)) return;

  var accept = (req.headers && req.headers.get && req.headers.get('accept')) || '';
  var isNavigate = req.mode === 'navigate' || accept.indexOf('text/html') >= 0;

  if (isNavigate) {
    /* index.html: network-first */
    event.respondWith(
      fetch(req).then(function (res) {
        if (res && res.ok) {
          var copy = res.clone();
          caches.open(CACHE).then(function (cache) { cache.put('./index.html', copy); });
        }
        return res;
      }).catch(function () {
        return caches.match('./index.html').then(function (hit) {
          return hit || caches.match('./');
        });
      })
    );
    return;
  }

  /* 정적 자산: cache-first, 뒤에서 최신본으로 갱신 */
  event.respondWith(
    caches.match(req).then(function (hit) {
      var net = fetch(req).then(function (res) {
        if (res && res.ok) {
          var copy = res.clone();
          caches.open(CACHE).then(function (cache) { cache.put(req, copy); });
        }
        return res;
      }).catch(function () { return hit; });
      return hit || net;
    })
  );
});
