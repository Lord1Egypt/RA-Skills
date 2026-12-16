---
name: apick
description: "에이픽(APICK) 한국 데이터·AI API 전체(331개 도구)를 쓰는 길잡이 스킬. 사업자조회, 신분증 진위, OCR, 계좌 실명, 택배, 등기·부동산, 차량, 세무 증명, 웹페이지 Markdown·크롤·검색·딥 리서치, 문서 변환, TTS·STT, 이미지·영상 생성이 필요할 때 사용합니다. Use for any Korean data lookup or web page reading task via APICK."
---

# APICK — 한국 데이터·AI API 길잡이

에이픽은 331개 도구를 REST API 와 MCP 로 제공합니다. 이 스킬은 어떤 도구를 쓸지 고르고 호출하는 방법을 안내합니다.

## 준비

1. https://apick.app 에 가입하고 마이페이지에서 API 인증키를 발급받습니다(가입 시 1,000포인트 무료).
2. 인증키를 환경변수 `APICK_API_KEY` 로 둡니다. 키를 대화·코드·커밋·로그에 쓰지 않습니다.
3. 연결 방법 하나를 고릅니다.
   - MCP(권장): `claude mcp add --transport http apick https://apick.app/mcp/all --header "Authorization: Bearer $APICK_API_KEY"`
   - stdio: `npx -y apick-mcp` (환경변수 `APICK_API_KEY`)
   - REST: `POST https://apick.app/rest/<도구 경로>` + 헤더 `Authorization: Bearer $APICK_API_KEY`

## 도구 고르기

도구 이름을 모르면 MCP 의 `find_tools`(무료)로 먼저 찾습니다. 분야별 대표 도구:

- **APICK Finance** (7개) — 계좌 실명조회·1원 인증 등 대한민국 금융 확인 API: `transfer_1won`, `account_realname`, `bank_code`, `crypto_market`, `exchange_rate`, `loan_interest_rate`, `intl_interest_rate`
- **APICK Identity** (16개) — 신분증 진위확인·실명확인·개인정보 마스킹 API: `identi_card1`, `identi_card2`, `identi_card3`, `identi_card4`, `identi_card5`, `identi_card_image1`, `identi_card_image2`, `identi_card_image3`, `identi_card_image4`, `identi_card_image5`, `name_rrn_auth`, `hide_rrn` 외
- **APICK OCR** (8개) — 이미지 텍스트 추출·신분증 OCR API: `ocr`, `business_doc_ocr`, `payment_card_ocr`, `ocr_identi1`, `ocr_identi2`, `ocr_identi3`, `ocr_identi4`, `ocr_identi5`
- **APICK Business** (153개) — 사업자·기업정보·택배·간편인증 기반 개인 데이터 조회 API: `biz_detail`, `venture_biz_info`, `ecommerce_registration`, `land_rt_price`, `req_pccc`, `get_pccc`, `get_car_flooding`, `get_car_scrap`, `vehicle_model_info`, `vehicle_catalog`, `vehicle_parts`, `vehicle_part` 외
- **APICK Web** (63개) — 도메인·IP 조회, 웹페이지 조회, 검색 API: `nslookup`, `reverse_ip`, `location`, `ip_intel`, `ip_history`, `whois`, `url_html`, `url_screenshot`, `url_similarity`, `google_search`, `google_image_search`, `google_news_search` 외
- **APICK Convert** (57개) — 문서·음성·이미지 파일 변환과 워터마크 API: `stt`, `tts_jobs_create`, `tts_gemini_create`, `tts_gemini_voices`, `tts_openai_create`, `tts_openai_voices`, `tts_options`, `tts_quote`, `tts_jobs_status`, `tts_jobs_cancel`, `tts_jobs_result`, `tts_jobs_subtitles` 외
- **APICK Vision** (8개) — 이미지·영상 분석과 물체 인식 API: `nsfw_detection`, `image_similarity`, `video_to_mp3`, `extract_video_thumbnail`, `word_cloud`, `face_detection`, `face_similarity`, `kyc_verify`
- **APICK AI** (19개) — LLM 챗·텍스트 도구·이미지 생성과 편집·영상 생성 API: `llm_models`, `llm_chat`, `text_summary`, `text_polish`, `image_generate`, `image_edit`, `image_batch_create`, `image_batch_status`, `image_batch_result`, `seedance_jobs_create`, `seedance_jobs_status`, `veo_jobs_create` 외

서비스 하나만 쓸 때는 `apick-<서비스>` 스킬(예: `apick-web-reader`, `apick-biz-detail`)을 설치하면 입력 표와 호출 예시를 바로 볼 수 있습니다.

## 지킬 것

- 필수 입력이 없으면 사용자에게 먼저 묻고, 실패한 호출을 반복하지 않습니다(실패 요청은 차감되지 않습니다).
- 휴대폰 승인이 필요한 `req_*` 도구는 사용자가 승인한 뒤 `get_*` 로 결과를 받습니다.
- 개인정보가 담긴 응답은 필요한 항목만 보여 주고 저장하지 않습니다.
- 요금은 응답의 `api.cost` 와 https://apick.app 에서 확인합니다.
- 연동 가이드: https://apick.app/dev_guide/mcp
