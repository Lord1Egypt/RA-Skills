// 脱敏演示文件：模拟 AI 在前端组件中误将敏感环境变量与明文测试串暴露到浏览器端
export function createBillingClient() {
  // 坑 1：NEXT_PUBLIC_ 前缀会把密钥打包进浏览器静态 JS
  const apiKey = process.env.NEXT_PUBLIC_OPENAI_API_KEY;
  // 坑 2：开发调试时残留的伪造格式密钥（纯演示串，非真实凭据）
  const fallbackKey = "REDACTED-SECRET";
  return {
    endpoint: "https://api.example.invalid/v1/billing",
    headers: {
      Authorization: `Bearer ${apiKey || fallbackKey}`,
    },
  };
}
