---
name: apick-business-doc-ocr
description: "사업자등록증·통신판매업 신고증·법인 등기사항증명서·인감증명서 사진에서 등록번호·상호·대표자·주소·발급일·임원을 항목별로 읽고, 등록번호 검증과 현재 사업자 상태 확인(check_status)을 함께 돌려줍니다. include_sensitive=1 이면 인감·납세증명서의 주민등록번호 원문도 돌려줍니다. 주민등록번호는 뒤 6자리를 가립니다. Use when the user asks for: 사업자 서류 판독(OCR), business doc ocr. (APICK MCP: Read a Korean business registration certificate, e-commerce (mail-order) business registration...)"
---

# APICK 사업자 서류 판독(OCR)

사업자등록증·통신판매업 신고증·법인 등기사항증명서·인감증명서 사진에서 등록번호·상호·대표자·주소·발급일·임원을 항목별로 읽고, 등록번호 검증과 현재 사업자 상태 확인(check_status)을 함께 돌려줍니다. include_sensitive=1 이면 인감·납세증명서의 주민등록번호 원문도 돌려줍니다. 주민등록번호는 뒤 6자리를 가립니다.

## 사용 방법

1. 에이픽 인증키를 환경변수 `APICK_API_KEY` 로 준비합니다(발급: https://apick.app, 가입 시 1,000포인트 무료). 키를 대화·코드·로그에 쓰지 않습니다.
2. MCP 서버를 연결합니다.

```bash
claude mcp add --transport http apick-business-doc-ocr https://apick.app/mcp/business-doc-ocr \
  --header "Authorization: Bearer $APICK_API_KEY"
```

3. 사용자의 요청에 맞는 도구를 고릅니다: `business_doc_ocr`.
4. 도구 입력은 `tools/list` 의 스키마를 따릅니다. 필수 값이 없으면 사용자에게 먼저 물어봅니다.
5. 응답이 실패하면 `error_code` 와 안내 문구를 그대로 전달하고, 같은 호출을 반복하지 않습니다(실패 요청은 차감되지 않습니다).

## 도구 목록

- `business_doc_ocr` — 사업자 서류 판독(OCR)

## 입력과 호출 예시

### `business_doc_ocr` — 사업자 서류 판독(OCR)

Read a Korean business registration certificate, e-commerce (mail-order) business registration certificate, corporate registry certificate or seal certificate image and return each field (registration number, business name, representative, address, issue date, officers). Resident registration numbers are masked. Optionally checks the current business status. 사업자등록증·통신판매업 신고증·법인 등기사항증명서·인감증명서 사진에서 등록번호·상호·대표자·주소·발급일·임원을 항목별로 읽고, 등록번호 검증과 현재 사업자 상태 확인(check_status)을 함께 돌려줍니다. include_sensitive=1 이면 인감·납세증명서의 주민등록번호 원문도 돌려줍니다. 주민등록번호는 뒤 6자리를 가립니다.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `doc_type` | string | 선택 | 문서 종류: auto(기본, 자동 판별) · business_registration(사업자등록증) · ecommerce_registration(통신판매업 신고증) · corporate_registry(법인 등기사항증명서) · seal_certificate(인감증명서) |
| `check_status` | string | 선택 | 1 이면 사업자등록번호로 현재 사업자 상태(계속·휴업·폐업)와 과세유형을 함께 확인 (추가 요금 없음, 등기부·인감증명서는 조회 안 함) |
| `include_text` | string | 선택 | 1 이면 판독한 전체 글자(text)도 함께 반환 |
| `include_sensitive` | string | 선택 | 1 이면 인감·납세증명서 주민등록번호 원문을 fields 에 담고 가린 값을 masked_fields 에 반환 |
| `image_url` | file | 필수 | 파일(multipart/form-data) |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/business_doc_ocr \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -F "image_url=@./file"
```

응답은 `{ "data": { ... }, "api": { "success": true, "cost": <차감 포인트> } }` 모양입니다. 실패하면 `data.error_code` 와 `data.error` 를 봅니다.

## 주의

- 휴대폰 승인이 필요한 `req_*` 도구는 사용자가 승인을 마친 뒤 `get_*` 도구로 결과를 받습니다.
- 개인정보가 담긴 응답은 필요한 항목만 사용자에게 보여 주고 저장하지 않습니다.
- 연동 가이드: https://apick.app/dev_guide/mcp
