/**
 * 가정 프리셋 병합.
 *
 * 물건마다 안 바뀌는 값(매수주체, 법무사 보수, 강제집행 비용, 대출 금리…)을 파일 하나에
 * 담아두고 재사용한다. 매번 손으로 넣어야 하면 그게 이 도구를 안 쓰게 되는 이유가 된다.
 *
 * 규칙 하나: **프리셋은 밑에 깔고 실제 값이 이긴다.**
 * 자료에서 확인한 사실이 저장된 가정에 덮이면 확인한 의미가 없어진다.
 */

/**
 * @param {object} input 이번 물건의 입력 (확인된 값)
 * @param {object|null|undefined} presetInput 프리셋의 기본 가정
 * @returns {object} 병합 결과
 */
export function mergePreset(input, presetInput) {
  if (!presetInput || typeof presetInput !== 'object') return input ?? {};
  const out = { ...presetInput, ...(input ?? {}) };

  for (const [key, base] of Object.entries(presetInput)) {
    if (!base || typeof base !== 'object' || Array.isArray(base)) continue;

    const actual = input?.[key];
    const merged = { ...base };
    // null은 "모른다"이지 "0"이 아니다. null인 칸에는 프리셋 가정이 살아남는다.
    for (const [k, v] of Object.entries(actual ?? {})) {
      if (v !== null && v !== undefined) merged[k] = v;
    }
    out[key] = merged;
  }
  return out;
}
